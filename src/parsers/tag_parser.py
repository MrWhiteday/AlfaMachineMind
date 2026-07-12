"""
AlfaMachineMind — TIA Portal Tag Tablosu Parser
PLC tag tablolarını XML veya CSV formatından ayrıştırır.
"""
import csv
import pandas as pd
from pathlib import Path
from typing import Any
from lxml import etree

from src.parsers.base_parser import BaseParser


class TagInfo:
    """Tek bir PLC tag'inin bilgilerini tutar."""

    def __init__(self, name: str, address: str, data_type: str,
                 comment: str = "", table_name: str = ""):
        self.name = name
        self.address = address
        self.data_type = data_type
        self.comment = comment
        self.table_name = table_name
        self.category = self._detect_category(address)
        self.component = ""
        self.location = ""

    def _detect_category(self, address: str) -> str:
        """Adrese göre tag kategorisini belirler."""
        addr = address.upper().strip()
        if addr.startswith("%I"):
            return "input"
        elif addr.startswith("%Q"):
            return "output"
        elif addr.startswith("%M"):
            return "memory"
        elif addr.startswith("%DB") or addr.startswith("DB"):
            return "datablock"
        elif addr.startswith("%T"):
            return "timer"
        elif addr.startswith("%C"):
            return "counter"
        else:
            return "unknown"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "address": self.address,
            "data_type": self.data_type,
            "comment": self.comment,
            "category": self.category,
            "table_name": self.table_name,
            "component": self.component,
            "location": self.location,
        }

    def __repr__(self) -> str:
        return f"TagInfo({self.name}, {self.address}, {self.data_type})"


class TagParser(BaseParser):
    """TIA Portal PLC tag tablosunu ayrıştırır."""

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        self.tags: list[TagInfo] = []

    def parse(self) -> dict[str, Any]:
        """Tag tablosunu parse eder. XML veya CSV formatını otomatik algılar."""
        if not self.validate():
            return self.results

        suffix = self.file_path.suffix.lower()
        if suffix == ".xml":
            self._parse_xml()
        elif suffix == ".csv":
            self._parse_csv()
        elif suffix == ".xlsx":
            self._parse_xlsx()
        else:
            self._add_error(f"Desteklenmeyen dosya formatı: {suffix}")
            return self.results

        self.results = {
            "tags": [tag.to_dict() for tag in self.tags],
            "summary": self._generate_summary(),
        }
        return self.results

    def _parse_xml(self):
        """TIA Portal XML export formatını ayrıştırır."""
        try:
            tree = etree.parse(str(self.file_path))
            root = tree.getroot()
        except etree.XMLSyntaxError as e:
            self._add_error(f"XML parse hatası: {e}")
            return

        # Tag tablolarını bul
        tag_tables = root.findall(".//SW.Tags.PlcTagTable")
        if not tag_tables:
            self._add_warning("XML dosyasında tag tablosu bulunamadı.")
            return

        for table in tag_tables:
            table_name = self._get_attribute_text(table, "Name")

            # Tablodaki tag'leri bul
            plc_tags = table.findall(".//SW.Tags.PlcTag")
            for plc_tag in plc_tags:
                tag_info = self._parse_single_tag(plc_tag, table_name)
                if tag_info:
                    self.tags.append(tag_info)

    def _parse_single_tag(self, tag_element, table_name: str) -> TagInfo | None:
        """Tek bir PLC tag XML elementini ayrıştırır."""
        name = self._get_attribute_text(tag_element, "Name")
        address = self._get_attribute_text(tag_element, "LogicalAddress")
        data_type = self._get_attribute_text(tag_element, "DataTypeName")

        if not name or not address:
            self._add_warning(f"Eksik tag bilgisi (isim veya adres yok): {etree.tostring(tag_element, encoding='unicode')[:100]}")
            return None

        # Yorum bilgisini al (MultilingualText yapısı)
        comment = self._get_comment(tag_element)

        return TagInfo(
            name=name,
            address=address,
            data_type=data_type or "Bool",
            comment=comment,
            table_name=table_name,
        )

    def _get_attribute_text(self, element, attr_name: str) -> str:
        """AttributeList içindeki bir özelliğin metnini alır."""
        attr_list = element.find("AttributeList")
        if attr_list is not None:
            attr = attr_list.find(attr_name)
            if attr is not None and attr.text:
                return attr.text.strip()
        return ""

    def _get_comment(self, tag_element) -> str:
        """Tag'in yorum bilgisini çıkarır (MultilingualText yapısından)."""
        # Önce tr-TR dilini ara
        for item in tag_element.iter("MultilingualTextItem"):
            attr_list = item.find("AttributeList")
            if attr_list is not None:
                culture = attr_list.find("Culture")
                text = attr_list.find("Text")
                if culture is not None and text is not None and text.text:
                    # Türkçe varsa tercih et
                    if culture.text and "tr" in culture.text.lower():
                        return text.text.strip()

        # Türkçe yoksa herhangi bir dili al
        for item in tag_element.iter("MultilingualTextItem"):
            attr_list = item.find("AttributeList")
            if attr_list is not None:
                text = attr_list.find("Text")
                if text is not None and text.text:
                    return text.text.strip()

        return ""

    def _parse_csv(self):
        """CSV formatındaki tag tablosunu ayrıştırır."""
        try:
            with open(self.file_path, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)

                # Sütun adlarını normalize et
                if reader.fieldnames is None:
                    self._add_error("CSV dosyası boş veya başlık satırı yok.")
                    return

                for row in reader:
                    tag_info = self._parse_csv_row(row)
                    if tag_info:
                        self.tags.append(tag_info)

        except Exception as e:
            self._add_error(f"CSV parse hatası: {e}")

    def _parse_xlsx(self):
        """Excel (XLSX) formatındaki tag tablosunu ayrıştırır."""
        try:
            df = pd.read_excel(self.file_path)
            df = df.fillna("")
            
            for index, row in df.iterrows():
                row_dict = row.to_dict()
                tag_info = self._parse_csv_row(row_dict)
                if tag_info:
                    self.tags.append(tag_info)

        except Exception as e:
            self._add_error(f"XLSX parse hatası: {e}")

    def _parse_csv_row(self, row: dict) -> TagInfo | None:
        """CSV'deki tek bir satırı ayrıştırır."""
        # Farklı sütun adı varyasyonlarını destekle
        name = (row.get("Tag Adı") or row.get("Name") or
                row.get("Tag Name") or row.get("TagName") or "").strip()
        address = (row.get("Adres") or row.get("Address") or
                   row.get("LogicalAddress") or row.get("Logical Address") or "").strip()
        data_type = (row.get("Veri Tipi") or row.get("DataType") or
                     row.get("Data Type") or row.get("DataTypeName") or "Bool").strip()
        comment = (row.get("Açıklama") or row.get("Comment") or
                   row.get("Description") or "").strip()

        if not name or not address:
            return None

        tag = TagInfo(
            name=name,
            address=address,
            data_type=data_type,
            comment=comment,
            table_name="CSV Import",
        )

        # CSV'de ek bileşen/konum bilgisi varsa
        tag.component = (row.get("Bileşen") or row.get("Component") or "").strip()
        tag.location = (row.get("Konum") or row.get("Location") or "").strip()

        return tag

    def _generate_summary(self) -> dict[str, Any]:
        """Tag tablosu özet bilgisi oluşturur."""
        categories = {}
        for tag in self.tags:
            cat = tag.category
            categories[cat] = categories.get(cat, 0) + 1

        return {
            "total_tags": len(self.tags),
            "categories": categories,
            "input_count": categories.get("input", 0),
            "output_count": categories.get("output", 0),
            "memory_count": categories.get("memory", 0),
            "datablock_count": categories.get("datablock", 0),
        }

    def get_tags(self) -> list[TagInfo]:
        """Ayrıştırılmış tag listesini döndürür."""
        return self.tags

    def get_tags_by_category(self, category: str) -> list[TagInfo]:
        """Belirli kategorideki tag'leri döndürür."""
        return [t for t in self.tags if t.category == category]

    def find_tag_by_name(self, name: str) -> TagInfo | None:
        """İsme göre tag arar."""
        for tag in self.tags:
            if tag.name == name:
                return tag
        return None

    def find_tag_by_address(self, address: str) -> TagInfo | None:
        """Adrese göre tag arar."""
        for tag in self.tags:
            if tag.address == address:
                return tag
        return None
