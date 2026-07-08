"""
AlfaMachineMind — TIA Portal Program Bloğu Parser
PLC program bloklarını (OB, FB, FC) XML formatından ayrıştırır.
Kontrol zincirleri, blok hiyerarşisi ve tag referanslarını çıkarır.
"""
from pathlib import Path
from typing import Any
from lxml import etree

from src.parsers.base_parser import BaseParser


class BlockInterface:
    """Bir program bloğunun interface tanımını tutar."""

    def __init__(self):
        self.inputs: list[dict[str, str]] = []
        self.outputs: list[dict[str, str]] = []
        self.statics: list[dict[str, str]] = []
        self.temps: list[dict[str, str]] = []


class NetworkInfo:
    """Bir network'ün bilgilerini tutar."""

    def __init__(self, network_id: str = ""):
        self.id = network_id
        self.title: str = ""
        self.comment: str = ""
        self.logic_description: str = ""
        self.referenced_tags: list[str] = []
        self.called_blocks: list[dict[str, Any]] = []
        self.call_parameters: list[dict[str, str]] = []

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "comment": self.comment,
            "logic_description": self.logic_description,
            "referenced_tags": self.referenced_tags,
            "called_blocks": self.called_blocks,
            "call_parameters": self.call_parameters,
        }


class BlockInfo:
    """Bir program bloğunun tüm bilgilerini tutar."""

    def __init__(self):
        self.name: str = ""
        self.number: int = 0
        self.block_type: str = ""  # OB, FB, FC, DB
        self.language: str = ""  # LAD, FBD, SCL, STL
        self.comment: str = ""
        self.interface = BlockInterface()
        self.networks: list[NetworkInfo] = []
        self.called_blocks: list[dict[str, Any]] = []  # Bu bloğun çağırdığı bloklar
        self.all_referenced_tags: list[str] = []  # Tüm referans edilen tag'ler

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "number": self.number,
            "block_type": self.block_type,
            "language": self.language,
            "comment": self.comment,
            "interface": {
                "inputs": self.interface.inputs,
                "outputs": self.interface.outputs,
                "statics": self.interface.statics,
                "temps": self.interface.temps,
            },
            "networks": [n.to_dict() for n in self.networks],
            "called_blocks": self.called_blocks,
            "all_referenced_tags": list(set(self.all_referenced_tags)),
            "network_count": len(self.networks),
        }


class ProgramParser(BaseParser):
    """TIA Portal PLC program bloklarını ayrıştırır."""

    # Desteklenen blok tipleri
    BLOCK_TYPE_MAP = {
        "SW.Blocks.OB": "OB",
        "SW.Blocks.FB": "FB",
        "SW.Blocks.FC": "FC",
        "SW.Blocks.DB": "DB",
    }

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        self.blocks: list[BlockInfo] = []

    def parse(self) -> dict[str, Any]:
        """Program bloğunu parse eder."""
        if not self.validate():
            return self.results

        try:
            tree = etree.parse(str(self.file_path))
            root = tree.getroot()
        except etree.XMLSyntaxError as e:
            self._add_error(f"XML parse hatası: {e}")
            return self.results

        # Blok tiplerini ara
        for xml_tag, block_type in self.BLOCK_TYPE_MAP.items():
            for block_elem in root.findall(f".//{xml_tag}"):
                block = self._parse_block(block_elem, block_type)
                if block:
                    self.blocks.append(block)

        self.results = {
            "blocks": [b.to_dict() for b in self.blocks],
            "summary": self._generate_summary(),
        }
        return self.results

    def _parse_block(self, element, block_type: str) -> BlockInfo | None:
        """Tek bir program bloğunu ayrıştırır."""
        block = BlockInfo()
        block.block_type = block_type

        # Temel bilgileri al
        attr_list = element.find("AttributeList")
        if attr_list is not None:
            name_elem = attr_list.find("Name")
            block.name = name_elem.text.strip() if name_elem is not None and name_elem.text else ""

            number_elem = attr_list.find("Number")
            block.number = int(number_elem.text) if number_elem is not None and number_elem.text else 0

            lang_elem = attr_list.find("ProgrammingLanguage")
            block.language = lang_elem.text.strip() if lang_elem is not None and lang_elem.text else ""

            comment_elem = attr_list.find("BlockComment")
            block.comment = comment_elem.text.strip() if comment_elem is not None and comment_elem.text else ""

            # Interface tanımını al
            interface_elem = attr_list.find("Interface")
            if interface_elem is not None:
                block.interface = self._parse_interface(interface_elem)

        if not block.name:
            self._add_warning("İsimsiz blok bulundu, atlanıyor.")
            return None

        # Network'leri ayrıştır
        object_list = element.find("ObjectList")
        if object_list is not None:
            compile_units = object_list.findall(
                ".//SW.Blocks.CompileUnit"
            )
            for idx, cu in enumerate(compile_units):
                network = self._parse_network(cu, idx + 1)
                if network:
                    block.networks.append(network)
                    # Tag referanslarını topla
                    block.all_referenced_tags.extend(network.referenced_tags)
                    # Çağrılan blokları topla
                    block.called_blocks.extend(network.called_blocks)

        return block

    def _parse_interface(self, interface_elem) -> BlockInterface:
        """Blok interface tanımını ayrıştırır."""
        iface = BlockInterface()

        # Namespace'i bul (Siemens farklı versiyonlarda farklı namespace kullanıyor)
        ns_map = {}
        for elem in interface_elem.iter():
            if elem.tag.startswith("{"):
                ns_uri = elem.tag.split("}")[0].strip("{")
                ns_map["si"] = ns_uri
                break

        # Section'ları bul
        sections = interface_elem.findall(".//{%s}Section" % ns_map.get("si", "")) if ns_map else []

        # Namespace yoksa doğrudan ara
        if not sections:
            sections = interface_elem.findall(".//Section")

        for section in sections:
            section_name = section.get("Name", "").lower()
            members = section.findall("Member") if not ns_map else section.findall(
                "{%s}Member" % ns_map.get("si", "")
            )

            # Namespace'siz de dene
            if not members:
                members = section.findall("Member")

            for member in members:
                member_info = {
                    "name": member.get("Name", ""),
                    "datatype": member.get("Datatype", ""),
                }
                # Yorum bilgisi
                comment_elem = member.find("Comment")
                if comment_elem is not None and comment_elem.text:
                    member_info["comment"] = comment_elem.text.strip()
                else:
                    member_info["comment"] = ""

                if section_name == "input":
                    iface.inputs.append(member_info)
                elif section_name == "output":
                    iface.outputs.append(member_info)
                elif section_name == "static":
                    iface.statics.append(member_info)
                elif section_name in ("temp", "inout"):
                    iface.temps.append(member_info)

        return iface

    def _parse_network(self, compile_unit, index: int) -> NetworkInfo | None:
        """Tek bir network'ü ayrıştırır."""
        network = NetworkInfo(f"N{index}")

        attr_list = compile_unit.find("AttributeList")
        if attr_list is None:
            return None

        # Başlık ve yorum
        title_elem = attr_list.find("Title")
        network.title = title_elem.text.strip() if title_elem is not None and title_elem.text else f"Network {index}"

        comment_elem = attr_list.find("Comment")
        network.comment = comment_elem.text.strip() if comment_elem is not None and comment_elem.text else ""

        # NetworkSource içindeki FlgNet'i analiz et
        network_source = attr_list.find("NetworkSource")
        if network_source is not None:
            self._parse_flgnet(network_source, network)

        return network

    def _parse_flgnet(self, network_source, network: NetworkInfo):
        """FlgNet (LAD/FBD network) yapısını analiz eder."""

        # LogicDescription (SCL benzeri mantık açıklaması)
        for logic_desc in network_source.iter("LogicDescription"):
            if logic_desc.text:
                network.logic_description = logic_desc.text.strip()

        # Global değişken referanslarını bul
        for access in network_source.iter("Access"):
            scope = access.get("Scope", "")

            if scope == "GlobalVariable":
                # Global tag referansı
                for component in access.iter("Component"):
                    tag_name = component.get("Name", "")
                    if tag_name and tag_name not in network.referenced_tags:
                        network.referenced_tags.append(tag_name)

            elif scope == "LocalVariable":
                # Lokal değişken (interface üyesi)
                for component in access.iter("Component"):
                    tag_name = component.get("Name", "")
                    if tag_name and tag_name not in network.referenced_tags:
                        network.referenced_tags.append(tag_name)

        # Blok çağrılarını bul
        for call in network_source.iter("Call"):
            call_info = self._parse_call(call)
            if call_info:
                network.called_blocks.append(call_info)

                # Çağrı parametrelerinden de tag referanslarını çıkar
                for param in call_info.get("parameters", []):
                    linked_tag = param.get("linked_tag", "")
                    if linked_tag and linked_tag not in network.referenced_tags:
                        network.referenced_tags.append(linked_tag)

    def _parse_call(self, call_element) -> dict[str, Any] | None:
        """Bir blok çağrısını ayrıştırır."""
        call_info_elem = call_element.find("CallInfo")
        if call_info_elem is None:
            # CallInfo yoksa element özelliklerinden dene
            block_type = call_element.get("BlockType", "")
            block_number = call_element.get("BlockNumber", "")
            if block_type and block_number:
                return {
                    "block_name": f"{block_type}{block_number}",
                    "block_type": block_type,
                    "block_number": int(block_number) if block_number.isdigit() else 0,
                    "instance_db": "",
                    "parameters": [],
                }
            return None

        block_name = call_info_elem.get("Name", "")
        block_type = call_info_elem.get("BlockType", "")

        # Instance DB bilgisi (FB çağrılarında)
        instance_db = ""
        instance_elem = call_info_elem.find("Instance")
        if instance_elem is not None:
            instance_db = instance_elem.get("Name", "")

        # Parametreleri ayrıştır
        parameters = []
        for param in call_info_elem.findall("Parameter"):
            param_info = {
                "name": param.get("Name", ""),
                "section": param.get("Section", ""),
                "type": param.get("Type", ""),
                "linked_tag": "",
            }

            # Bağlantılı global değişkeni bul
            for access in param.iter("Access"):
                if access.get("Scope") == "GlobalVariable":
                    for component in access.iter("Component"):
                        param_info["linked_tag"] = component.get("Name", "")

            parameters.append(param_info)

        return {
            "block_name": block_name,
            "block_type": block_type,
            "block_number": int(call_element.get("BlockNumber", "0") or "0"),
            "instance_db": instance_db,
            "parameters": parameters,
        }

    def _generate_summary(self) -> dict[str, Any]:
        """Parse özet bilgisi."""
        all_tags = set()
        all_called = []

        for block in self.blocks:
            all_tags.update(block.all_referenced_tags)
            all_called.extend(block.called_blocks)

        return {
            "total_blocks": len(self.blocks),
            "block_types": {b.block_type: b.name for b in self.blocks},
            "total_networks": sum(len(b.networks) for b in self.blocks),
            "total_referenced_tags": len(all_tags),
            "referenced_tag_list": sorted(all_tags),
            "called_blocks": [
                {"name": c["block_name"], "type": c["block_type"]}
                for c in all_called
            ],
        }

    def get_blocks(self) -> list[BlockInfo]:
        """Parse edilen blok listesini döndürür."""
        return self.blocks

    def get_block_by_name(self, name: str) -> BlockInfo | None:
        """İsme göre blok arar."""
        for block in self.blocks:
            if block.name == name:
                return block
        return None

    def get_all_control_chains(self) -> list[dict[str, Any]]:
        """Tüm bloklardaki kontrol zincirlerini döndürür."""
        chains = []
        for block in self.blocks:
            for network in block.networks:
                if network.logic_description:
                    chains.append({
                        "block": block.name,
                        "network": network.title,
                        "logic": network.logic_description,
                        "tags": network.referenced_tags,
                    })
        return chains

    def get_call_hierarchy(self) -> dict[str, list[str]]:
        """Blok çağırma hiyerarşisini döndürür."""
        hierarchy = {}
        for block in self.blocks:
            called_names = list(set(
                c["block_name"] for c in block.called_blocks if c["block_name"]
            ))
            if called_names:
                hierarchy[block.name] = called_names
        return hierarchy
