"""
AlfaMachineMind — SQLite Veritabanı Şeması ve Yönetimi
Machine Knowledge Model'in veri depolama katmanı.
"""
import sqlite3
import json
from pathlib import Path
from typing import Any
import logging

logger = logging.getLogger("AlfaMachineMind")


class KnowledgeDatabase:
    """SQLite tabanlı makine bilgi veritabanı."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn: sqlite3.Connection | None = None

    def connect(self):
        """Veritabanına bağlan ve şemayı oluştur."""
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._create_schema()
        logger.info(f"Veritabanı bağlantısı kuruldu: {self.db_path}")

    def close(self):
        """Veritabanı bağlantısını kapat."""
        if self.conn:
            self.conn.close()
            self.conn = None

    def _create_schema(self):
        """Veritabanı tablolarını oluşturur."""
        cursor = self.conn.cursor()

        # ═══════════════════════════════════════
        # Tag'ler tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                address TEXT NOT NULL,
                data_type TEXT DEFAULT 'Bool',
                comment TEXT DEFAULT '',
                category TEXT DEFAULT '',
                table_name TEXT DEFAULT '',
                component TEXT DEFAULT '',
                location TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ═══════════════════════════════════════
        # Bileşenler tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS components (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                component_type TEXT NOT NULL,
                description TEXT DEFAULT '',
                properties TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ═══════════════════════════════════════
        # Alarmlar tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alarms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alarm_number INTEGER NOT NULL UNIQUE,
                name TEXT NOT NULL,
                trigger_tag TEXT DEFAULT '',
                trigger_condition TEXT DEFAULT '',
                alarm_class TEXT DEFAULT '',
                priority TEXT DEFAULT '',
                alarm_text TEXT DEFAULT '',
                additional_condition TEXT DEFAULT '',
                timeout_value INTEGER DEFAULT 0,
                component_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (component_id) REFERENCES components(id)
            )
        """)

        # ═══════════════════════════════════════
        # Program blokları tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS program_blocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                block_type TEXT NOT NULL,
                block_number INTEGER DEFAULT 0,
                language TEXT DEFAULT '',
                comment TEXT DEFAULT '',
                interface_json TEXT DEFAULT '{}',
                networks_json TEXT DEFAULT '[]',
                called_blocks_json TEXT DEFAULT '[]',
                referenced_tags_json TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ═══════════════════════════════════════
        # İlişkiler tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_type TEXT NOT NULL,
                source_name TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_name TEXT NOT NULL,
                relationship_type TEXT NOT NULL,
                details TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_type, source_name, target_type, target_name, relationship_type)
            )
        """)

        # ═══════════════════════════════════════
        # Kontrol zincirleri tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS control_chains (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                block_name TEXT NOT NULL,
                network_title TEXT DEFAULT '',
                logic_description TEXT DEFAULT '',
                involved_tags_json TEXT DEFAULT '[]',
                chain_type TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ═══════════════════════════════════════
        # Watch List tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS watch_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tag_name TEXT NOT NULL,
                tag_address TEXT DEFAULT '',
                priority TEXT DEFAULT 'normal',
                read_interval_ms INTEGER DEFAULT 1000,
                reason TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(tag_name)
            )
        """)

        # ═══════════════════════════════════════
        # Makine genel bilgileri tablosu
        # ═══════════════════════════════════════
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS machine_info (
                key TEXT PRIMARY KEY,
                value TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # İndeksler
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tags_address ON tags(address)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tags_category ON tags(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_alarms_trigger ON alarms(trigger_tag)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relationships_source ON relationships(source_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relationships_target ON relationships(target_name)")

        self.conn.commit()

    # ═══════════════════════════════════════
    # Tag İşlemleri
    # ═══════════════════════════════════════

    def insert_tag(self, tag_data: dict[str, Any]):
        """Tek bir tag ekler."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO tags (name, address, data_type, comment, category, table_name, component, location)
            VALUES (:name, :address, :data_type, :comment, :category, :table_name, :component, :location)
        """, tag_data)
        self.conn.commit()

    def insert_tags_batch(self, tags: list[dict[str, Any]]):
        """Toplu tag ekleme."""
        cursor = self.conn.cursor()
        cursor.executemany("""
            INSERT OR REPLACE INTO tags (name, address, data_type, comment, category, table_name, component, location)
            VALUES (:name, :address, :data_type, :comment, :category, :table_name, :component, :location)
        """, tags)
        self.conn.commit()

    def get_all_tags(self) -> list[dict[str, Any]]:
        """Tüm tag'leri döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM tags ORDER BY address")
        return [dict(row) for row in cursor.fetchall()]

    def get_tags_by_category(self, category: str) -> list[dict[str, Any]]:
        """Kategoriye göre tag'leri döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM tags WHERE category = ? ORDER BY address", (category,))
        return [dict(row) for row in cursor.fetchall()]

    def find_tag_by_name(self, name: str) -> dict[str, Any] | None:
        """İsme göre tag arar."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM tags WHERE name = ?", (name,))
        row = cursor.fetchone()
        return dict(row) if row else None

    # ═══════════════════════════════════════
    # Bileşen İşlemleri
    # ═══════════════════════════════════════

    def insert_component(self, name: str, comp_type: str,
                         description: str = "", properties: dict = None):
        """Bileşen ekler."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO components (name, component_type, description, properties)
            VALUES (?, ?, ?, ?)
        """, (name, comp_type, description, json.dumps(properties or {}, ensure_ascii=False)))
        self.conn.commit()
        return cursor.lastrowid

    def get_all_components(self) -> list[dict[str, Any]]:
        """Tüm bileşenleri döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM components ORDER BY component_type, name")
        return [dict(row) for row in cursor.fetchall()]

    def get_components_by_type(self, comp_type: str) -> list[dict[str, Any]]:
        """Tipe göre bileşenleri döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM components WHERE component_type = ?", (comp_type,))
        return [dict(row) for row in cursor.fetchall()]

    # ═══════════════════════════════════════
    # Alarm İşlemleri
    # ═══════════════════════════════════════

    def insert_alarm(self, alarm_data: dict[str, Any]):
        """Alarm ekler."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO alarms
            (alarm_number, name, trigger_tag, trigger_condition, alarm_class,
             priority, alarm_text, additional_condition, timeout_value, component_id)
            VALUES (:alarm_number, :name, :trigger_tag, :trigger_condition,
                    :alarm_class, :priority, :alarm_text,
                    :additional_condition, :timeout_value, :component_id)
        """, {**alarm_data, "component_id": alarm_data.get("component_id")})
        self.conn.commit()

    def insert_alarms_batch(self, alarms: list[dict[str, Any]]):
        """Toplu alarm ekleme."""
        cursor = self.conn.cursor()
        for alarm in alarms:
            alarm.setdefault("component_id", None)
            cursor.execute("""
                INSERT OR REPLACE INTO alarms
                (alarm_number, name, trigger_tag, trigger_condition, alarm_class,
                 priority, alarm_text, additional_condition, timeout_value, component_id)
                VALUES (:alarm_number, :name, :trigger_tag, :trigger_condition,
                        :alarm_class, :priority, :alarm_text,
                        :additional_condition, :timeout_value, :component_id)
            """, alarm)
        self.conn.commit()

    def get_all_alarms(self) -> list[dict[str, Any]]:
        """Tüm alarmları döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM alarms ORDER BY alarm_number")
        return [dict(row) for row in cursor.fetchall()]

    # ═══════════════════════════════════════
    # Program Blok İşlemleri
    # ═══════════════════════════════════════

    def insert_program_block(self, block_data: dict[str, Any]):
        """Program bloğu ekler."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO program_blocks
            (name, block_type, block_number, language, comment,
             interface_json, networks_json, called_blocks_json, referenced_tags_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            block_data["name"],
            block_data["block_type"],
            block_data.get("block_number", 0),
            block_data.get("language", ""),
            block_data.get("comment", ""),
            json.dumps(block_data.get("interface", {}), ensure_ascii=False),
            json.dumps(block_data.get("networks", []), ensure_ascii=False),
            json.dumps(block_data.get("called_blocks", []), ensure_ascii=False),
            json.dumps(block_data.get("all_referenced_tags", []), ensure_ascii=False),
        ))
        self.conn.commit()

    def get_all_program_blocks(self) -> list[dict[str, Any]]:
        """Tüm program bloklarını döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM program_blocks ORDER BY block_type, block_number")
        rows = []
        for row in cursor.fetchall():
            r = dict(row)
            r["interface"] = json.loads(r.pop("interface_json", "{}"))
            r["networks"] = json.loads(r.pop("networks_json", "[]"))
            r["called_blocks"] = json.loads(r.pop("called_blocks_json", "[]"))
            r["referenced_tags"] = json.loads(r.pop("referenced_tags_json", "[]"))
            rows.append(r)
        return rows

    # ═══════════════════════════════════════
    # İlişki İşlemleri
    # ═══════════════════════════════════════

    def insert_relationship(self, source_type: str, source_name: str,
                            target_type: str, target_name: str,
                            rel_type: str, details: str = ""):
        """İlişki ekler."""
        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO relationships
                (source_type, source_name, target_type, target_name, relationship_type, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (source_type, source_name, target_type, target_name, rel_type, details))
            self.conn.commit()
        except sqlite3.IntegrityError:
            pass  # Duplicate ilişki, atla

    def get_relationships_for(self, name: str) -> list[dict[str, Any]]:
        """Bir bileşenin tüm ilişkilerini döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM relationships
            WHERE source_name = ? OR target_name = ?
            ORDER BY relationship_type
        """, (name, name))
        return [dict(row) for row in cursor.fetchall()]

    # ═══════════════════════════════════════
    # Kontrol Zinciri İşlemleri
    # ═══════════════════════════════════════

    def insert_control_chain(self, block_name: str, network_title: str,
                             logic: str, tags: list[str], chain_type: str = ""):
        """Kontrol zinciri ekler."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO control_chains
            (block_name, network_title, logic_description, involved_tags_json, chain_type)
            VALUES (?, ?, ?, ?, ?)
        """, (block_name, network_title, logic,
              json.dumps(tags, ensure_ascii=False), chain_type))
        self.conn.commit()

    def get_all_control_chains(self) -> list[dict[str, Any]]:
        """Tüm kontrol zincirlerini döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM control_chains ORDER BY block_name")
        rows = []
        for row in cursor.fetchall():
            r = dict(row)
            r["involved_tags"] = json.loads(r.pop("involved_tags_json", "[]"))
            rows.append(r)
        return rows

    # ═══════════════════════════════════════
    # Watch List İşlemleri
    # ═══════════════════════════════════════

    def insert_watch_item(self, tag_name: str, tag_address: str = "",
                          priority: str = "normal",
                          read_interval_ms: int = 1000, reason: str = ""):
        """Watch list'e tag ekler."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO watch_list
            (tag_name, tag_address, priority, read_interval_ms, reason)
            VALUES (?, ?, ?, ?, ?)
        """, (tag_name, tag_address, priority, read_interval_ms, reason))
        self.conn.commit()

    def get_watch_list(self) -> list[dict[str, Any]]:
        """Watch list'i döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM watch_list ORDER BY priority, tag_name")
        return [dict(row) for row in cursor.fetchall()]

    # ═══════════════════════════════════════
    # Makine Bilgisi İşlemleri
    # ═══════════════════════════════════════

    def set_machine_info(self, key: str, value: str):
        """Makine bilgisi ekler/günceller."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO machine_info (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        """, (key, value))
        self.conn.commit()

    def get_machine_info(self, key: str) -> str | None:
        """Makine bilgisini getirir."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM machine_info WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else None

    def get_all_machine_info(self) -> dict[str, str]:
        """Tüm makine bilgilerini döndürür."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT key, value FROM machine_info")
        return {row["key"]: row["value"] for row in cursor.fetchall()}

    # ═══════════════════════════════════════
    # İstatistikler
    # ═══════════════════════════════════════

    def get_statistics(self) -> dict[str, int]:
        """Veritabanı istatistiklerini döndürür."""
        cursor = self.conn.cursor()
        stats = {}
        for table in ["tags", "components", "alarms", "program_blocks",
                       "relationships", "control_chains", "watch_list"]:
            cursor.execute(f"SELECT COUNT(*) as cnt FROM {table}")
            stats[table] = cursor.fetchone()["cnt"]
        return stats
