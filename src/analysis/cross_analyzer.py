"""
AlfaMachineMind — Çapraz Analiz Modülü
Farklı kaynaklardan gelen verileri birleştirir ve ilişkilendirir.
Tag ↔ Program ↔ Bileşen ↔ Alarm eşleştirmesi yapar.
"""
from typing import Any
import logging
import re

logger = logging.getLogger("AlfaMachineMind")


class CrossAnalyzer:
    """Çapraz analiz: tag'ler, program blokları, alarmlar ve dokümanları ilişkilendirir."""

    def __init__(self):
        self.tags: list[dict[str, Any]] = []
        self.blocks: list[dict[str, Any]] = []
        self.alarms: list[dict[str, Any]] = []
        self.io_entries: list[dict[str, str]] = []

        # Analiz sonuçları
        self.components: list[dict[str, Any]] = []
        self.relationships: list[dict[str, Any]] = []
        self.issues: list[dict[str, str]] = []  # Tespit edilen sorunlar

    def load_data(self, tags: list[dict], blocks: list[dict],
                  alarms: list[dict], io_entries: list[dict] = None):
        """Analiz edilecek verileri yükler."""
        self.tags = tags or []
        self.blocks = blocks or []
        self.alarms = alarms or []
        self.io_entries = io_entries or []

    def analyze(self) -> dict[str, Any]:
        """Tam çapraz analiz çalıştırır."""
        logger.info("Çapraz analiz başlıyor...")

        # Adım 1: IO dokümanından ek bilgileri tag'lere eşleştir
        self._enrich_tags_from_io()

        # Adım 2: Bileşenleri tespit et
        self._detect_components()

        # Adım 3: Tag-Blok ilişkilerini kur
        self._analyze_tag_block_relationships()

        # Adım 4: Alarm-Bileşen ilişkilerini kur
        self._analyze_alarm_relationships()

        # Adım 5: Sorunları/eksikleri tespit et
        self._detect_issues()

        logger.info(
            f"Çapraz analiz tamamlandı: "
            f"{len(self.components)} bileşen, "
            f"{len(self.relationships)} ilişki, "
            f"{len(self.issues)} sorun tespit edildi."
        )

        return {
            "components": self.components,
            "relationships": self.relationships,
            "issues": self.issues,
        }

    def _enrich_tags_from_io(self):
        """IO listesindeki ek bilgileri tag'lere ekler."""
        if not self.io_entries:
            return

        # IO girdilerini tag adına göre indeksle
        io_by_tag = {}
        for entry in self.io_entries:
            tag_name = (entry.get("Tag Adı") or entry.get("Tag Name") or
                        entry.get("Name") or "").strip()
            if tag_name:
                io_by_tag[tag_name] = entry

        enriched_count = 0
        for tag in self.tags:
            io_data = io_by_tag.get(tag["name"])
            if io_data:
                # Bileşen bilgisi
                component = (io_data.get("Bileşen") or io_data.get("Component") or "").strip()
                if component and not tag.get("component"):
                    tag["component"] = component

                # Konum bilgisi
                location = (io_data.get("Konum") or io_data.get("Location") or "").strip()
                if location and not tag.get("location"):
                    tag["location"] = location

                enriched_count += 1

        if enriched_count:
            logger.info(f"IO listesinden {enriched_count} tag zenginleştirildi.")

    def _detect_components(self):
        """Tag'lerden ve bloklardan makine bileşenlerini tespit eder."""
        component_map = {}

        # Tag yorumlarından ve isimlerinden bileşen tespiti
        for tag in self.tags:
            name = tag["name"]
            comment = tag.get("comment", "")
            component_type = tag.get("component", "")

            # Motor tespiti
            if self._is_motor_related(name, comment):
                motor_name = self._extract_component_name(name, "Motor")
                if motor_name and motor_name not in component_map:
                    component_map[motor_name] = {
                        "name": motor_name,
                        "type": "motor",
                        "description": self._extract_motor_description(name, comment),
                        "properties": {},
                        "related_tags": [],
                    }
                if motor_name:
                    component_map[motor_name]["related_tags"].append(name)

            # VFD/Sürücü tespiti
            elif self._is_vfd_related(name, comment):
                vfd_name = self._extract_component_name(name, "VFD")
                if vfd_name and vfd_name not in component_map:
                    component_map[vfd_name] = {
                        "name": vfd_name,
                        "type": "vfd",
                        "description": comment,
                        "properties": {},
                        "related_tags": [],
                    }
                if vfd_name:
                    component_map[vfd_name]["related_tags"].append(name)

            # Sensör tespiti
            elif self._is_sensor_related(name, comment):
                sensor_name = name
                if sensor_name not in component_map:
                    component_map[sensor_name] = {
                        "name": sensor_name,
                        "type": "sensor",
                        "description": comment,
                        "properties": {"location": tag.get("location", "")},
                        "related_tags": [name],
                    }

            # Valf tespiti
            elif self._is_valve_related(name, comment):
                valve_name = self._extract_component_name(name, "Valve")
                if valve_name and valve_name not in component_map:
                    component_map[valve_name] = {
                        "name": valve_name,
                        "type": "valve",
                        "description": comment,
                        "properties": {},
                        "related_tags": [],
                    }
                if valve_name:
                    component_map[valve_name]["related_tags"].append(name)

            # Güvenlik elemanı tespiti
            elif self._is_safety_related(name, comment):
                safety_name = name
                if safety_name not in component_map:
                    component_map[safety_name] = {
                        "name": safety_name,
                        "type": "safety",
                        "description": comment,
                        "properties": {},
                        "related_tags": [name],
                    }

            # Silindir tespiti (pnömatik)
            elif self._is_cylinder_related(name, comment):
                cyl_name = self._extract_component_name(name, "Cylinder")
                if cyl_name and cyl_name not in component_map:
                    component_map[cyl_name] = {
                        "name": cyl_name,
                        "type": "cylinder",
                        "description": comment,
                        "properties": {},
                        "related_tags": [],
                    }
                if cyl_name:
                    component_map[cyl_name]["related_tags"].append(name)

        self.components = list(component_map.values())
        logger.info(f"{len(self.components)} bileşen tespit edildi.")

    def _analyze_tag_block_relationships(self):
        """Tag'ler ve program blokları arasındaki ilişkileri analiz eder."""
        for block in self.blocks:
            block_name = block["name"]
            ref_tags = block.get("all_referenced_tags", [])

            for tag_name in ref_tags:
                # Tag hangi bloklarda kullanılıyor
                self.relationships.append({
                    "source_type": "program_block",
                    "source_name": block_name,
                    "target_type": "tag",
                    "target_name": tag_name,
                    "relationship_type": "uses_tag",
                    "details": "",
                })

            # Blok çağırma ilişkileri
            for called in block.get("called_blocks", []):
                called_name = called.get("block_name", "")
                if called_name:
                    self.relationships.append({
                        "source_type": "program_block",
                        "source_name": block_name,
                        "target_type": "program_block",
                        "target_name": called_name,
                        "relationship_type": "calls",
                        "details": f"Instance DB: {called.get('instance_db', '')}",
                    })

                    # Parametre bağlantıları
                    for param in called.get("parameters", []):
                        linked_tag = param.get("linked_tag", "")
                        if linked_tag:
                            self.relationships.append({
                                "source_type": "program_block",
                                "source_name": called_name,
                                "target_type": "tag",
                                "target_name": linked_tag,
                                "relationship_type": f"param_{param.get('section', 'unknown')}",
                                "details": f"Parametre: {param.get('name', '')}",
                            })

        # Bileşen-Tag ilişkileri
        for comp in self.components:
            for tag_name in comp.get("related_tags", []):
                self.relationships.append({
                    "source_type": "component",
                    "source_name": comp["name"],
                    "target_type": "tag",
                    "target_name": tag_name,
                    "relationship_type": "has_tag",
                    "details": "",
                })

    def _analyze_alarm_relationships(self):
        """Alarm-bileşen ilişkilerini analiz eder."""
        for alarm in self.alarms:
            trigger_tag = alarm.get("trigger_tag", "")
            if not trigger_tag:
                continue

            # Alarm'ın trigger tag'ini kullanan bileşeni bul
            for comp in self.components:
                if trigger_tag in comp.get("related_tags", []):
                    self.relationships.append({
                        "source_type": "alarm",
                        "source_name": alarm.get("name", ""),
                        "target_type": "component",
                        "target_name": comp["name"],
                        "relationship_type": "alerts_on",
                        "details": f"Alarm {alarm.get('alarm_number', '')}: {alarm.get('alarm_text', '')}",
                    })
                    break

            # Alarm-Tag ilişkisi
            self.relationships.append({
                "source_type": "alarm",
                "source_name": alarm.get("name", ""),
                "target_type": "tag",
                "target_name": trigger_tag,
                "relationship_type": "triggered_by",
                "details": alarm.get("trigger_condition", ""),
            })

    def _detect_issues(self):
        """Eksik veya tutarsız verileri tespit eder."""
        # Kullanılmayan tag'ler
        all_referenced = set()
        for block in self.blocks:
            all_referenced.update(block.get("all_referenced_tags", []))
        for alarm in self.alarms:
            trigger = alarm.get("trigger_tag", "")
            if trigger:
                all_referenced.add(trigger)

        for tag in self.tags:
            if tag["name"] not in all_referenced and tag["category"] in ("input", "output"):
                self.issues.append({
                    "type": "unused_tag",
                    "severity": "warning",
                    "message": f"Tag '{tag['name']}' ({tag['address']}) hiçbir program bloğunda veya alarmda kullanılmıyor. Yedek olabilir.",
                })

        # Alarmsız motor/sürücü bileşenler
        alarm_tags = {a.get("trigger_tag", "") for a in self.alarms}
        for comp in self.components:
            if comp["type"] in ("motor", "vfd"):
                has_alarm = any(
                    t in alarm_tags for t in comp.get("related_tags", [])
                )
                if not has_alarm:
                    self.issues.append({
                        "type": "no_alarm",
                        "severity": "info",
                        "message": f"Bileşen '{comp['name']}' ({comp['type']}) için alarm tanımı bulunamadı.",
                    })

        # Program bloğunda referans edilen ama tag tablosunda olmayan tag'ler
        tag_names = {t["name"] for t in self.tags}
        for block in self.blocks:
            for ref_tag in block.get("all_referenced_tags", []):
                # Local variable'ları atla (i_, o_, s_ prefix'li)
                if ref_tag.startswith(("i_", "o_", "s_")):
                    continue
                if ref_tag not in tag_names:
                    self.issues.append({
                        "type": "missing_tag",
                        "severity": "warning",
                        "message": f"Blok '{block['name']}' tag '{ref_tag}' referans ediyor ama tag tablosunda bulunamadı.",
                    })

    # ═══════════════════════════════════════
    # Bileşen Tespit Yardımcıları
    # ═══════════════════════════════════════

    def _is_motor_related(self, name: str, comment: str) -> bool:
        text = f"{name} {comment}".lower()
        return any(kw in text for kw in ["motor", "fan_motor", "pump"])

    def _is_vfd_related(self, name: str, comment: str) -> bool:
        text = f"{name} {comment}".lower()
        return any(kw in text for kw in ["vfd", "frekans", "inverter", "sürücü", "drive"])

    def _is_sensor_related(self, name: str, comment: str) -> bool:
        text = f"{name} {comment}".lower()
        return any(kw in text for kw in ["sensor", "sensör", "prox", "algılama", "detect"])

    def _is_valve_related(self, name: str, comment: str) -> bool:
        text = f"{name} {comment}".lower()
        return any(kw in text for kw in ["valve", "valf", "solenoid"])

    def _is_safety_related(self, name: str, comment: str) -> bool:
        text = f"{name} {comment}".lower()
        return any(kw in text for kw in ["safety", "e_stop", "güvenlik", "acil", "emergency"])

    def _is_cylinder_related(self, name: str, comment: str) -> bool:
        text = f"{name} {comment}".lower()
        return any(kw in text for kw in ["cyl", "silindir", "piston", "stopper", "clamp", "kelepçe"])

    def _extract_component_name(self, tag_name: str, default_prefix: str) -> str:
        """Tag adından bileşen adını çıkarır."""
        # VFD01_Ready → VFD01
        # Motor2_Running → Motor2
        # Fan_Motor_Start → Fan_Motor
        parts = tag_name.split("_")

        if len(parts) >= 2:
            # İlk iki parçayı al (VFD01, Motor2, Fan_Motor, vb.)
            prefix = parts[0]
            # Prefix'e numara dahil mi kontrol et
            if re.search(r'\d', prefix):
                return prefix  # VFD01, Motor2 gibi
            else:
                # İkinci parça numara içeriyorsa birleştir
                if len(parts) > 1 and re.search(r'\d', parts[1]):
                    return f"{parts[0]}_{parts[1]}"
                else:
                    return f"{parts[0]}_{parts[1]}"

        return f"{default_prefix}_{tag_name}"

    def _extract_motor_description(self, name: str, comment: str) -> str:
        """Motor açıklamasını çıkarır."""
        if comment:
            return comment
        return f"Motor: {name}"

    def get_components(self) -> list[dict[str, Any]]:
        """Tespit edilen bileşenleri döndürür."""
        return self.components

    def get_relationships(self) -> list[dict[str, Any]]:
        """Kurulan ilişkileri döndürür."""
        return self.relationships

    def get_issues(self) -> list[dict[str, str]]:
        """Tespit edilen sorunları döndürür."""
        return self.issues
