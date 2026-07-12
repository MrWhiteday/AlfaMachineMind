"""
AlfaMachineMind — Smart Context Builder
Kullanıcının sorusundaki anahtar kelimeleri analiz ederek, SQLite veritabanından
sadece o soruya yanıt verebilmek için gereken spesifik bağlamı (context) çeker.
"""
import re
import sqlite3
from pathlib import Path
from typing import Any, List, Dict
import logging

from config.settings import DEFAULT_OUTPUT_DIR, DB_FILENAME
from src.runtime.data_poller import CurrentValueBuffer

logger = logging.getLogger("AlfaMachineMind")

class SmartContextBuilder:
    def __init__(self, db_path: Path = None):
        if db_path is None:
            self.db_path = DEFAULT_OUTPUT_DIR / DB_FILENAME
        else:
            self.db_path = Path(db_path)

    def build_context(self, user_query: str) -> str:
        """Kullanıcı sorusuna göre bir context (bağlam) metni üretir."""
        if not self.db_path.exists():
            return "HATA: Knowledge Model veritabanı bulunamadı. Lütfen önce Commissioning (öğrenme) sürecini çalıştırın."
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # Soruya göre tag ve bileşenleri bul
                keywords = self._extract_keywords(user_query)
                
                # Bağlamı oluştur
                context_parts = []
                
                # 1. Makine Genel Durumu (Hep eklenmeli ki sistemin ne olduğunu anlasın)
                machine_info = self._get_machine_overview(conn)
                context_parts.append(machine_info)
                
                # Eğer soru çok kısaysa veya sadece 'merhaba' gibiyse anahtar kelime çıkmayabilir
                if keywords:
                    # 2. İlgili Bileşenler (Components)
                    components_info = self._get_relevant_components(conn, keywords)
                    if components_info:
                        context_parts.append(components_info)
                        
                    # 3. İlgili Tag'ler
                    tags_info = self._get_relevant_tags(conn, keywords)
                    if tags_info:
                        context_parts.append(tags_info)
                        
                    # 4. İlgili Alarmlar
                    alarms_info = self._get_relevant_alarms(conn, keywords)
                    if alarms_info:
                        context_parts.append(alarms_info)
                        
                    # 5. İlgili Kontrol Zincirleri (Logic/Program Blocks)
                    logic_info = self._get_relevant_logic(conn, keywords)
                    if logic_info:
                        context_parts.append(logic_info)
                else:
                    context_parts.append("\nKullanıcı sorusunda spesifik bir makine bileşeni (tag, alarm, motor) tespit edilemedi. Genel makine bilgilerini kullanarak yardımcı olabilirsiniz.")
                
                return "\n\n".join(context_parts)
                
        except Exception as e:
            logger.error(f"Context Builder Hatası: {e}")
            return f"Sistem hatası oluştu: {str(e)}"

    def _extract_keywords(self, text: str) -> List[str]:
        """Metinden olası tag, bileşen veya genel isimleri çıkarır."""
        # En az 3 harfli kelimeleri al, noktalama işaretlerini temizle
        words = re.findall(r'\b[A-Za-z0-9_]{3,}\b', text)
        
        # Gereksiz Türkçe bağlaçları/kelimeleri eleyebiliriz
        stopwords = {"bir", "ile", "için", "nasıl", "neden", "ne", "zaman", "hangi", "var", "yok", "mı", "mi", "gibi", "eğer", "veya"}
        
        keywords = [w for w in words if w.lower() not in stopwords]
        return list(set(keywords))

    def _get_machine_overview(self, conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        
        # Toplam sayıları çek
        cursor.execute("SELECT COUNT(*) FROM tags")
        tag_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM components")
        comp_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM alarms")
        alarm_count = cursor.fetchone()[0]
        
        # Ek bilgileri çek (Çalışma Prensibi, Saha Notları)
        cursor.execute("SELECT key, value FROM machine_info WHERE key IN ('machine_principle', 'field_notes')")
        extras = {row['key']: row['value'] for row in cursor.fetchall()}
        
        principle_text = extras.get('machine_principle', '').strip()
        notes_text = extras.get('field_notes', '').strip()
        
        overview = f"### 🏭 Makine Genel Özeti\n"
        overview += f"Bu sistem {tag_count} Tag, {comp_count} ana bileşen ve {alarm_count} alarm içeren bir endüstriyel makinedir.\n"
        overview += f"Sen bu makinenin \"AlfaMachineMind Expert\" isimli dijital uzmanısın.\n\n"
        
        if principle_text:
            overview += f"**Senin Zihnine Kazınmış Çalışma Prensipleri (Kendi Bilgin):**\n{principle_text}\n\n"
            
        if notes_text:
            overview += f"**Senin Sahadaki Özel Tecrübelerin (Bizzat yaşadıkların):**\n{notes_text}\n\n"
            
        return overview

    def _get_relevant_components(self, conn: sqlite3.Connection, keywords: List[str]) -> str:
        cursor = conn.cursor()
        found_comps = []
        
        for kw in keywords:
            cursor.execute("SELECT * FROM components WHERE name LIKE ? OR description LIKE ? LIMIT 5", (f"%{kw}%", f"%{kw}%"))
            rows = cursor.fetchall()
            for r in rows:
                if dict(r) not in found_comps:
                    found_comps.append(dict(r))
                    
        if not found_comps:
            return ""
            
        res = "### ⚙️ İlgili Bileşenler\n"
        for c in found_comps:
            res += f"- **Bileşen:** {c['name']} (Tip: {c['component_type']}) - {c['description']}\n"
        return res

    def _get_relevant_tags(self, conn: sqlite3.Connection, keywords: List[str]) -> str:
        cursor = conn.cursor()
        found_tags = []
        
        for kw in keywords:
            cursor.execute("SELECT * FROM tags WHERE name LIKE ? OR comment LIKE ? LIMIT 10", (f"%{kw}%", f"%{kw}%"))
            rows = cursor.fetchall()
            for r in rows:
                if dict(r) not in found_tags:
                    found_tags.append(dict(r))
                    
        if not found_tags:
            return ""
            
        res = "### 🏷️ İlgili Tagler (Sinyaller)\n"
        for t in found_tags:
            tag_name = t['name']
            live_val = CurrentValueBuffer.get_value(tag_name)
            
            live_str = ""
            if live_val is not None:
                live_str = f" | [CANLI DEĞER: {live_val}]"
                
            res += f"- **{tag_name}** [{t['address']}] ({t['data_type']}){live_str}: {t['comment']} (Kategori: {t['category']}, Konum: {t['location']})\n"
        return res

    def _get_relevant_alarms(self, conn: sqlite3.Connection, keywords: List[str]) -> str:
        cursor = conn.cursor()
        found_alarms = []
        
        for kw in keywords:
            cursor.execute("SELECT * FROM alarms WHERE name LIKE ? OR alarm_text LIKE ? OR trigger_tag LIKE ? LIMIT 5", 
                           (f"%{kw}%", f"%{kw}%", f"%{kw}%"))
            rows = cursor.fetchall()
            for r in rows:
                if dict(r) not in found_alarms:
                    found_alarms.append(dict(r))
                    
        if not found_alarms:
            return ""
            
        res = "### 🚨 İlgili Alarmlar\n"
        for a in found_alarms:
            res += f"- **Alarm [{a['alarm_number']}] {a['name']}** (Sınıf: {a['alarm_class']}): Tetikleyen -> {a['trigger_tag']} | Mesaj: {a['alarm_text']}\n"
        return res

    def _get_relevant_logic(self, conn: sqlite3.Connection, keywords: List[str]) -> str:
        cursor = conn.cursor()
        found_logic = []
        
        for kw in keywords:
            cursor.execute("SELECT * FROM control_chains WHERE logic_description LIKE ? OR involved_tags_json LIKE ? LIMIT 5", 
                           (f"%{kw}%", f"%{kw}%"))
            rows = cursor.fetchall()
            for r in rows:
                if dict(r) not in found_logic:
                    found_logic.append(dict(r))
                    
        if not found_logic:
            return ""
            
        res = "### 🧠 İlgili Program / Kontrol Mantığı\n"
        for l in found_logic:
            logic_str = l['logic_description'].replace('\n', ' ').strip()
            res += f"- **Blok:** {l['block_name']} ({l['network_title']})\n  - **Mantık:** {logic_str}\n"
        return res
