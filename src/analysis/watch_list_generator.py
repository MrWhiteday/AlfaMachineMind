"""
AlfaMachineMind — Watch List Generator
Kontrol zincirlerinden izlenmesi gereken tag'leri belirler.
Her tag'e kritiklik seviyesi ve okuma periyodu atar.
"""
from typing import Any
import logging

from config.settings import (
    WATCH_CRITICAL_INTERVAL_MS,
    WATCH_IMPORTANT_INTERVAL_MS,
    WATCH_NORMAL_INTERVAL_MS,
)

logger = logging.getLogger("AlfaMachineMind")


class WatchListGenerator:
    """Makinenin izlenmesi gereken tag listesini oluşturur."""

    # Kritik tag pattern'leri
    CRITICAL_PATTERNS = [
        "e_stop", "safety", "güvenlik", "acil", "emergency",
        "fault", "error", "hata", "arıza",
    ]

    IMPORTANT_PATTERNS = [
        "motor", "vfd", "drive", "sürücü",
        "running", "çalışıyor",
        "mode", "mod",
        "step", "adım",
        "alarm",
        "pressure", "basınç",
    ]

    def __init__(self):
        self.tags: list[dict[str, Any]] = []
        self.control_chains: list[dict[str, Any]] = []
        self.alarms: list[dict[str, Any]] = []
        self.watch_items: list[dict[str, Any]] = []

    def load_data(self, tags: list[dict], control_chains: list[dict],
                  alarms: list[dict]):
        """Analiz verilerini yükler."""
        self.tags = tags or []
        self.control_chains = control_chains or []
        self.alarms = alarms or []

    def generate(self) -> list[dict[str, Any]]:
        """Watch list'i oluşturur."""
        logger.info("Watch list oluşturuluyor...")

        tag_priority_map: dict[str, dict[str, Any]] = {}

        # Adım 1: Kontrol zincirlerindeki tag'leri ekle
        self._add_from_control_chains(tag_priority_map)

        # Adım 2: Alarm trigger tag'lerini ekle
        self._add_from_alarms(tag_priority_map)

        # Adım 3: Giriş/çıkış tag'lerini ekle (henüz eklenmemişse)
        self._add_io_tags(tag_priority_map)

        # Adım 4: Durum tag'lerini ekle
        self._add_status_tags(tag_priority_map)

        # Watch list'i oluştur
        self.watch_items = []
        for tag_name, info in tag_priority_map.items():
            self.watch_items.append({
                "tag_name": tag_name,
                "tag_address": info.get("address", ""),
                "priority": info["priority"],
                "read_interval_ms": info["interval"],
                "reason": info["reason"],
            })

        # Önceliğe göre sırala
        priority_order = {"critical": 0, "important": 1, "normal": 2}
        self.watch_items.sort(key=lambda x: priority_order.get(x["priority"], 99))

        logger.info(f"Watch list oluşturuldu: {len(self.watch_items)} tag")
        return self.watch_items

    def _add_from_control_chains(self, tag_map: dict):
        """Kontrol zincirlerindeki tag'leri ekler."""
        for chain in self.control_chains:
            chain_type = chain.get("chain_type", "")
            tags = chain.get("involved_tags", [])
            block_name = chain.get("block_name", "")
            network = chain.get("network_title", "")

            for tag_name in tags:
                # Local variable'ları atla
                if tag_name.startswith(("i_", "o_", "s_")):
                    continue

                priority = self._determine_priority(tag_name, chain_type)
                interval = self._get_interval(priority)
                reason = f"Kontrol zincirinde kullanılıyor: {block_name} → {network}"

                self._update_tag_map(tag_map, tag_name, priority, interval, reason)

    def _add_from_alarms(self, tag_map: dict):
        """Alarm trigger tag'lerini ekler."""
        for alarm in self.alarms:
            tag_name = alarm.get("trigger_tag", "")
            if not tag_name:
                continue

            alarm_class = alarm.get("alarm_class", "").lower()
            alarm_text = alarm.get("alarm_text", "")

            if alarm_class == "error":
                priority = "critical"
            elif alarm_class == "warning":
                priority = "important"
            else:
                priority = "normal"

            interval = self._get_interval(priority)
            reason = f"Alarm tetikleyici: [{alarm.get('alarm_number', '')}] {alarm_text}"

            self._update_tag_map(tag_map, tag_name, priority, interval, reason)

    def _add_io_tags(self, tag_map: dict):
        """Henüz eklenmemiş giriş/çıkış tag'lerini ekler."""
        for tag in self.tags:
            tag_name = tag["name"]
            if tag_name in tag_map:
                continue

            category = tag.get("category", "")
            if category in ("input", "output"):
                priority = self._determine_priority(tag_name)
                interval = self._get_interval(priority)
                reason = f"{'Giriş' if category == 'input' else 'Çıkış'} sinyali: {tag.get('comment', '')}"

                self._update_tag_map(tag_map, tag_name, priority, interval, reason)

    def _add_status_tags(self, tag_map: dict):
        """Sistem durum tag'lerini ekler."""
        status_patterns = [
            "system_", "cycle_step", "part_count", "running",
            "auto_active", "manual_active",
        ]

        for tag in self.tags:
            tag_name = tag["name"]
            if tag_name in tag_map:
                continue

            name_lower = tag_name.lower()
            if any(p in name_lower for p in status_patterns):
                priority = "important"
                interval = self._get_interval(priority)
                reason = f"Sistem durum bilgisi: {tag.get('comment', '')}"
                self._update_tag_map(tag_map, tag_name, priority, interval, reason)

    def _determine_priority(self, tag_name: str, chain_type: str = "") -> str:
        """Tag'in öncelik seviyesini belirler."""
        name_lower = tag_name.lower()

        # Safety zinciri → her zaman kritik
        if chain_type == "safety":
            return "critical"

        # Kritik pattern'ler
        if any(p in name_lower for p in self.CRITICAL_PATTERNS):
            return "critical"

        # Önemli pattern'ler
        if any(p in name_lower for p in self.IMPORTANT_PATTERNS):
            return "important"

        return "normal"

    def _get_interval(self, priority: str) -> int:
        """Öncelik seviyesine göre okuma aralığını döndürür."""
        if priority == "critical":
            return WATCH_CRITICAL_INTERVAL_MS
        elif priority == "important":
            return WATCH_IMPORTANT_INTERVAL_MS
        else:
            return WATCH_NORMAL_INTERVAL_MS

    def _update_tag_map(self, tag_map: dict, tag_name: str,
                        priority: str, interval: int, reason: str):
        """Tag map'i günceller. Daha yüksek öncelik varsa güncelle."""
        # Tag'in adresini bul
        address = ""
        for tag in self.tags:
            if tag["name"] == tag_name:
                address = tag.get("address", "")
                break

        priority_order = {"critical": 0, "important": 1, "normal": 2}

        if tag_name in tag_map:
            existing = tag_map[tag_name]
            # Daha yüksek öncelik varsa güncelle
            if priority_order.get(priority, 99) < priority_order.get(existing["priority"], 99):
                existing["priority"] = priority
                existing["interval"] = interval
                existing["reason"] = reason
        else:
            tag_map[tag_name] = {
                "address": address,
                "priority": priority,
                "interval": interval,
                "reason": reason,
            }

    def get_summary(self) -> dict[str, Any]:
        """Watch list özetini döndürür."""
        priorities = {}
        total_bandwidth = 0

        for item in self.watch_items:
            p = item["priority"]
            priorities[p] = priorities.get(p, 0) + 1
            # Yaklaşık bant genişliği hesabı (1 tag ~ 4 byte)
            total_bandwidth += 4 * (1000 / item["read_interval_ms"])

        return {
            "total_tags": len(self.watch_items),
            "by_priority": priorities,
            "estimated_bandwidth_bytes_per_sec": round(total_bandwidth, 1),
        }
