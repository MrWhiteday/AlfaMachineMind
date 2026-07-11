"""
AlfaMachineMind — Data Poller (Canlı Veri Toplayıcı)
Belirtilen periyotlarda PLC'den tagleri okuyarak hafızada tutar.
"""
import time
import logging
import threading
from typing import Dict, Any

from src.runtime.plc_client import PLCClientFactory
from src.knowledge.model import KnowledgeModel

logger = logging.getLogger("AlfaMachineMind.Runtime.Poller")

class CurrentValueBuffer:
    """Anlık değerleri bellekte (Thread-Safe) tutan yapı"""
    _values: Dict[str, Any] = {}
    _lock = threading.Lock()

    @classmethod
    def set_value(cls, tag_name: str, value: Any):
        with cls._lock:
            cls._values[tag_name] = value

    @classmethod
    def get_value(cls, tag_name: str) -> Any:
        with cls._lock:
            return cls._values.get(tag_name, None)
            
    @classmethod
    def get_all(cls) -> Dict[str, Any]:
        with cls._lock:
            return cls._values.copy()


class DataPoller:
    def __init__(self, db_path, plc_ip="127.0.0.1", protocol="S7"):
        self.db_path = db_path
        self.client = PLCClientFactory.get_client(protocol)
        self.plc_ip = plc_ip
        self.is_running = False
        self._thread = None
        self.watch_list = []
        
    def start(self):
        if self.is_running:
            return
            
        # Watchlist'i veritabanından çek
        knowledge = KnowledgeModel(self.db_path.parent)
        self.watch_list = knowledge.db.get_all_watch_list()
        knowledge.close()
        
        logger.info(f"DataPoller: {len(self.watch_list)} adet tag okuma listesine alındı.")
        
        if not self.client.connect(self.plc_ip):
            logger.warning("DataPoller: Gerçek PLC bağlantısı sağlanamadı. İzleme döngüsü Mock modunda simüle edilecek veya duracak.")
            # İsteğe bağlı olarak MOCK'a fallback yapılabilir
            self.client = PLCClientFactory.get_client("MOCK")
            self.client.connect("127.0.0.1")

        self.is_running = True
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        logger.info("✅ DataPoller arka planda çalışmaya başladı.")

    def stop(self):
        self.is_running = False
        if self._thread:
            self._thread.join(timeout=2)
        self.client.disconnect()
        logger.info("DataPoller durduruldu.")

    def _poll_loop(self):
        while self.is_running:
            start_time = time.time()
            
            for item in self.watch_list:
                tag_name = item["tag_name"]
                address = item["address"]
                data_type = item["data_type"]
                
                # PLC'den Oku
                val = self.client.read_tag(address, data_type)
                
                # Belleğe Yaz
                if val is not None:
                    CurrentValueBuffer.set_value(tag_name, val)
            
            # Polling hızı ayarlaması (Basitçe 500ms döngü)
            elapsed = time.time() - start_time
            sleep_time = max(0.1, 0.5 - elapsed)
            time.sleep(sleep_time)
