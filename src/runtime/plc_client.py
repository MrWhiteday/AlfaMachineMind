"""
AlfaMachineMind — PLC Client (S7 & OPC UA)
Haberleşme protokollerini soyutlayan fabrika ve istemci sınıfları.
"""
import logging
import snap7
from snap7.util import get_bool, get_int, get_real

logger = logging.getLogger("AlfaMachineMind.Runtime.PLCClient")

class BasePLCClient:
    def connect(self, ip, rack=0, slot=1):
        raise NotImplementedError

    def disconnect(self):
        raise NotImplementedError

    def read_tag(self, address: str, data_type: str):
        """
        Adresi çözümler ve veriyi okur. 
        Örn: address='%I0.6', data_type='Bool'
        """
        raise NotImplementedError


class S7Client(BasePLCClient):
    """TIA Portal / PLCSIM Advanced S7 Communication İstemcisi"""
    def __init__(self):
        self.client = snap7.client.Client()
        self.connected = False

    def connect(self, ip, rack=0, slot=1):
        try:
            logger.info(f"S7 PLC'ye bağlanılıyor: {ip} (Rack: {rack}, Slot: {slot})")
            self.client.connect(ip, rack, slot)
            self.connected = self.client.get_connected()
            if self.connected:
                logger.info("✅ S7 PLC Bağlantısı Başarılı.")
            return self.connected
        except Exception as e:
            logger.error(f"❌ S7 Bağlantı Hatası: {e}")
            self.connected = False
            return False

    def disconnect(self):
        if self.connected:
            self.client.disconnect()
            self.connected = False
            logger.info("S7 Bağlantısı kesildi.")

    def read_tag(self, address: str, data_type: str):
        if not self.connected:
            return None
            
        try:
            # Temel adres çözümleme (Örn: %I0.6, %M10.0, %Q1.2)
            address = address.upper().replace('%', '')
            area = None
            db_num = 0
            start_byte = 0
            bit_index = 0
            size = 1 # Bool için 1 byte okumak yeterli
            
            if address.startswith('I') or address.startswith('E'):
                area = snap7.types.Areas.PE
                parts = address[1:].split('.')
                start_byte = int(parts[0])
                if len(parts) > 1:
                    bit_index = int(parts[1])
            elif address.startswith('Q') or address.startswith('A'):
                area = snap7.types.Areas.PA
                parts = address[1:].split('.')
                start_byte = int(parts[0])
                if len(parts) > 1:
                    bit_index = int(parts[1])
            elif address.startswith('M'):
                area = snap7.types.Areas.MK
                parts = address[1:].split('.')
                start_byte = int(parts[0])
                if len(parts) > 1:
                    bit_index = int(parts[1])
            else:
                return None # DB veya complex tipler şimdilik atlandı

            # PLC'den veriyi oku
            data = self.client.read_area(area, db_num, start_byte, size)
            
            if data_type.lower() == 'bool':
                return get_bool(data, 0, bit_index)
            # Int, Real vb. geliştirmeler eklenecek
            
            return data
            
        except Exception as e:
            logger.error(f"Okuma hatası ({address}): {e}")
            return None


class OPCUAClient(BasePLCClient):
    """Gelecek OPC UA Desteği için yer tutucu"""
    def connect(self, ip, rack=0, slot=1):
        logger.warning("OPC UA istemcisi henüz tam implemente edilmedi.")
        return False

    def disconnect(self):
        pass

    def read_tag(self, address: str, data_type: str):
        return None


class MockClient(BasePLCClient):
    """Testler ve simülasyon bağlantısı yokken kullanılacak sahte istemci"""
    def __init__(self):
        self.connected = False
        
    def connect(self, ip, rack=0, slot=1):
        logger.info(f"[MOCK] {ip} adresine sahte bağlantı kuruldu.")
        self.connected = True
        return True

    def disconnect(self):
        self.connected = False

    def read_tag(self, address: str, data_type: str):
        if not self.connected: return None
        # Rastgele / Sahte veri döndür
        if data_type.lower() == 'bool':
            # Örnek olarak Acil stoplar genelde True (Normalde Kapalı) döner
            if 'E_STOP' in address.upper() or 'ESTOP' in address.upper():
                return True
            return False 
        return 0


class PLCClientFactory:
    @staticmethod
    def get_client(protocol="S7") -> BasePLCClient:
        if protocol.upper() == "S7":
            return S7Client()
        elif protocol.upper() == "OPCUA":
            return OPCUAClient()
        elif protocol.upper() == "MOCK":
            return MockClient()
        else:
            raise ValueError(f"Bilinmeyen protokol: {protocol}")
