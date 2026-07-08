"""
AlfaMachineMind — Alarm Tablosu Parser
TIA Portal alarm tanımlarını XML formatından ayrıştırır.
"""
from pathlib import Path
from typing import Any
from lxml import etree

from src.parsers.base_parser import BaseParser


class AlarmInfo:
    """Tek bir alarm tanımının bilgilerini tutar."""

    def __init__(self):
        self.alarm_number: int = 0
        self.name: str = ""
        self.trigger_tag: str = ""
        self.trigger_condition: str = ""
        self.alarm_class: str = ""  # Error, Warning, Info
        self.priority: str = ""  # High, Medium, Low
        self.alarm_text: str = ""
        self.additional_condition: str = ""
        self.timeout_value: int = 0  # ms cinsinden

    def to_dict(self) -> dict[str, Any]:
        return {
            "alarm_number": self.alarm_number,
            "name": self.name,
            "trigger_tag": self.trigger_tag,
            "trigger_condition": self.trigger_condition,
            "alarm_class": self.alarm_class,
            "priority": self.priority,
            "alarm_text": self.alarm_text,
            "additional_condition": self.additional_condition,
            "timeout_value": self.timeout_value,
        }

    def __repr__(self) -> str:
        return f"AlarmInfo({self.alarm_number}: {self.name})"


class AlarmParser(BaseParser):
    """TIA Portal alarm tablosunu ayrıştırır."""

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        self.alarms: list[AlarmInfo] = []

    def parse(self) -> dict[str, Any]:
        """Alarm tablosunu parse eder."""
        if not self.validate():
            return self.results

        try:
            tree = etree.parse(str(self.file_path))
            root = tree.getroot()
        except etree.XMLSyntaxError as e:
            self._add_error(f"XML parse hatası: {e}")
            return self.results

        # Alarm tablosunu bul
        alarm_tables = root.findall(".//SW.AlarmTable")
        if not alarm_tables:
            self._add_warning("XML dosyasında alarm tablosu bulunamadı.")
            return self.results

        for table in alarm_tables:
            for alarm_elem in table.findall(".//SW.Alarm"):
                alarm = self._parse_single_alarm(alarm_elem)
                if alarm:
                    self.alarms.append(alarm)

        self.results = {
            "alarms": [a.to_dict() for a in self.alarms],
            "summary": self._generate_summary(),
        }
        return self.results

    def _parse_single_alarm(self, alarm_elem) -> AlarmInfo | None:
        """Tek bir alarm tanımını ayrıştırır."""
        alarm = AlarmInfo()
        attr_list = alarm_elem.find("AttributeList")

        if attr_list is None:
            self._add_warning("Alarm elementi AttributeList içermiyor.")
            return None

        # Temel bilgileri al
        alarm.alarm_number = self._get_int(attr_list, "AlarmNumber")
        alarm.name = self._get_text(attr_list, "Name")
        alarm.trigger_tag = self._get_text(attr_list, "TriggerTag")
        alarm.trigger_condition = self._get_text(attr_list, "TriggerCondition")
        alarm.alarm_class = self._get_text(attr_list, "AlarmClass")
        alarm.priority = self._get_text(attr_list, "Priority")
        alarm.additional_condition = self._get_text(attr_list, "AdditionalCondition")
        alarm.timeout_value = self._get_int(attr_list, "TimeoutValue")

        # Alarm metnini al
        alarm.alarm_text = self._get_alarm_text(alarm_elem)

        if not alarm.name:
            self._add_warning(f"İsimsiz alarm bulundu (No: {alarm.alarm_number})")

        return alarm

    def _get_text(self, attr_list, tag_name: str) -> str:
        """XML elementinden metin değeri alır."""
        elem = attr_list.find(tag_name)
        return elem.text.strip() if elem is not None and elem.text else ""

    def _get_int(self, attr_list, tag_name: str) -> int:
        """XML elementinden integer değer alır."""
        text = self._get_text(attr_list, tag_name)
        try:
            return int(text) if text else 0
        except ValueError:
            return 0

    def _get_alarm_text(self, alarm_elem) -> str:
        """Alarm metnini MultilingualText yapısından çıkarır."""
        # Türkçe metni ara
        for item in alarm_elem.iter("MultilingualTextItem"):
            attr_list = item.find("AttributeList")
            if attr_list is not None:
                culture = attr_list.find("Culture")
                text = attr_list.find("Text")
                if culture is not None and text is not None and text.text:
                    if culture.text and "tr" in culture.text.lower():
                        return text.text.strip()

        # Türkçe yoksa herhangi bir dili al
        for item in alarm_elem.iter("MultilingualTextItem"):
            attr_list = item.find("AttributeList")
            if attr_list is not None:
                text = attr_list.find("Text")
                if text is not None and text.text:
                    return text.text.strip()

        return ""

    def _generate_summary(self) -> dict[str, Any]:
        """Alarm tablosu özet bilgisi."""
        classes = {}
        priorities = {}
        trigger_tags = set()

        for alarm in self.alarms:
            cls = alarm.alarm_class or "Unknown"
            classes[cls] = classes.get(cls, 0) + 1

            pri = alarm.priority or "Unknown"
            priorities[pri] = priorities.get(pri, 0) + 1

            if alarm.trigger_tag:
                trigger_tags.add(alarm.trigger_tag)

        return {
            "total_alarms": len(self.alarms),
            "by_class": classes,
            "by_priority": priorities,
            "unique_trigger_tags": sorted(trigger_tags),
        }

    def get_alarms(self) -> list[AlarmInfo]:
        """Alarm listesini döndürür."""
        return self.alarms

    def get_alarms_by_class(self, alarm_class: str) -> list[AlarmInfo]:
        """Belirli sınıftaki alarmları döndürür."""
        return [a for a in self.alarms if a.alarm_class.lower() == alarm_class.lower()]

    def find_alarm_by_tag(self, tag_name: str) -> list[AlarmInfo]:
        """Belirli bir tag'e bağlı alarmları döndürür."""
        return [a for a in self.alarms if a.trigger_tag == tag_name]
