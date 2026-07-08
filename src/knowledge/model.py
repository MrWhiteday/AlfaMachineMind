"""
AlfaMachineMind — Knowledge Model
Makine bilgi modelinin üst düzey sorgu arayüzü.
Veritabanı ve JSON dosyalarını birleştirerek tutarlı bir bilgi modeli sunar.
"""
import json
from pathlib import Path
from typing import Any
import logging

from src.knowledge.database import KnowledgeDatabase

logger = logging.getLogger("AlfaMachineMind")


class KnowledgeModel:
    """Makine bilgi modelini yöneten üst düzey sınıf."""

    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # SQLite veritabanı
        db_path = self.output_dir / "machine_knowledge.db"
        self.db = KnowledgeDatabase(db_path)

        # JSON bilgi dosyaları dizini
        self.json_dir = self.output_dir / "knowledge_json"
        self.json_dir.mkdir(parents=True, exist_ok=True)

    def initialize(self):
        """Bilgi modelini başlat."""
        self.db.connect()
        logger.info("Knowledge Model başlatıldı.")

    def close(self):
        """Bilgi modelini kapat."""
        self.db.close()

    # ═══════════════════════════════════════
    # Veri Yükleme İşlemleri
    # ═══════════════════════════════════════

    def load_tags(self, tags: list[dict[str, Any]]):
        """Ayrıştırılmış tag verilerini modele yükler."""
        self.db.insert_tags_batch(tags)
        logger.info(f"{len(tags)} tag modele yüklendi.")

    def load_alarms(self, alarms: list[dict[str, Any]]):
        """Ayrıştırılmış alarm verilerini modele yükler."""
        self.db.insert_alarms_batch(alarms)
        logger.info(f"{len(alarms)} alarm modele yüklendi.")

    def load_program_block(self, block_data: dict[str, Any]):
        """Bir program bloğu verilerini modele yükler."""
        self.db.insert_program_block(block_data)

        # Kontrol zincirlerini kaydet
        for network in block_data.get("networks", []):
            logic = network.get("logic_description", "")
            if logic:
                self.db.insert_control_chain(
                    block_name=block_data["name"],
                    network_title=network.get("title", ""),
                    logic=logic,
                    tags=network.get("referenced_tags", []),
                    chain_type=self._detect_chain_type(logic),
                )

        logger.info(f"Program bloğu yüklendi: {block_data['name']}")

    def load_relationships(self, relationships: list[dict[str, Any]]):
        """İlişkileri modele yükler."""
        for rel in relationships:
            self.db.insert_relationship(
                source_type=rel["source_type"],
                source_name=rel["source_name"],
                target_type=rel["target_type"],
                target_name=rel["target_name"],
                rel_type=rel["relationship_type"],
                details=rel.get("details", ""),
            )
        logger.info(f"{len(relationships)} ilişki modele yüklendi.")

    def load_components(self, components: list[dict[str, Any]]):
        """Tespit edilen bileşenleri modele yükler."""
        for comp in components:
            self.db.insert_component(
                name=comp["name"],
                comp_type=comp["type"],
                description=comp.get("description", ""),
                properties=comp.get("properties", {}),
            )
        logger.info(f"{len(components)} bileşen modele yüklendi.")

    def load_watch_list(self, watch_items: list[dict[str, Any]]):
        """Watch list'i modele yükler."""
        for item in watch_items:
            self.db.insert_watch_item(
                tag_name=item["tag_name"],
                tag_address=item.get("tag_address", ""),
                priority=item.get("priority", "normal"),
                read_interval_ms=item.get("read_interval_ms", 1000),
                reason=item.get("reason", ""),
            )
        logger.info(f"{len(watch_items)} watch list öğesi yüklendi.")

    # ═══════════════════════════════════════
    # Sorgu İşlemleri
    # ═══════════════════════════════════════

    def get_machine_summary(self) -> dict[str, Any]:
        """Makinenin genel özetini döndürür."""
        stats = self.db.get_statistics()
        machine_info = self.db.get_all_machine_info()

        # Kategorilere göre tag sayıları
        tag_categories = {}
        for tag in self.db.get_all_tags():
            cat = tag["category"]
            tag_categories[cat] = tag_categories.get(cat, 0) + 1

        # Bileşen tipleri
        comp_types = {}
        for comp in self.db.get_all_components():
            ct = comp["component_type"]
            comp_types[ct] = comp_types.get(ct, 0) + 1

        # Alarm sınıfları
        alarm_classes = {}
        for alarm in self.db.get_all_alarms():
            ac = alarm["alarm_class"]
            alarm_classes[ac] = alarm_classes.get(ac, 0) + 1

        return {
            "machine_info": machine_info,
            "statistics": stats,
            "tag_categories": tag_categories,
            "component_types": comp_types,
            "alarm_classes": alarm_classes,
        }

    def query_component(self, name: str) -> dict[str, Any] | None:
        """Bir bileşenin tüm bilgilerini döndürür."""
        components = self.db.get_all_components()
        comp = None
        for c in components:
            if c["name"] == name:
                comp = c
                break
        if not comp:
            return None

        # İlişkilerini bul
        relationships = self.db.get_relationships_for(name)

        # İlgili tag'leri bul
        related_tags = [
            r["target_name"] for r in relationships
            if r["target_type"] == "tag"
        ]

        # İlgili alarmları bul
        related_alarms = []
        for tag in related_tags:
            alarms = self.db.get_all_alarms()
            for a in alarms:
                if a["trigger_tag"] == tag:
                    related_alarms.append(a)

        return {
            "component": comp,
            "relationships": relationships,
            "related_tags": related_tags,
            "related_alarms": related_alarms,
        }

    def get_control_chain_for_tag(self, tag_name: str) -> list[dict[str, Any]]:
        """Bir tag'in dahil olduğu kontrol zincirlerini döndürür."""
        chains = self.db.get_all_control_chains()
        return [c for c in chains if tag_name in c.get("involved_tags", [])]

    # ═══════════════════════════════════════
    # JSON Export
    # ═══════════════════════════════════════

    def export_to_json(self):
        """Tüm bilgi modelini JSON dosyalarına export eder."""
        # Makine modeli
        model = {
            "summary": self.get_machine_summary(),
            "tags": self.db.get_all_tags(),
            "components": self.db.get_all_components(),
            "alarms": self.db.get_all_alarms(),
            "program_blocks": self.db.get_all_program_blocks(),
            "control_chains": self.db.get_all_control_chains(),
            "watch_list": self.db.get_watch_list(),
        }

        # Ana model dosyası
        model_path = self.json_dir / "machine_model.json"
        with open(model_path, "w", encoding="utf-8") as f:
            json.dump(model, f, ensure_ascii=False, indent=2, default=str)

        logger.info(f"Bilgi modeli JSON olarak export edildi: {model_path}")
        return model_path

    # ═══════════════════════════════════════
    # Yardımcı Metodlar
    # ═══════════════════════════════════════

    def _detect_chain_type(self, logic: str) -> str:
        """Mantık açıklamasından kontrol zinciri tipini tespit eder."""
        logic_lower = logic.lower()
        if "safety" in logic_lower or "güvenlik" in logic_lower:
            return "safety"
        elif "motor" in logic_lower or "vfd" in logic_lower:
            return "motor_control"
        elif "step" in logic_lower or "adım" in logic_lower:
            return "sequence"
        elif "alarm" in logic_lower:
            return "alarm"
        elif "mode" in logic_lower or "mod" in logic_lower:
            return "mode_control"
        else:
            return "general"
