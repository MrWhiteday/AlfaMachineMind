"""
AlfaMachineMind — LLM Agent
Gemini API entegrasyonu ve Expert Chatbot kişiliği.
"""
import os
import logging
import google.generativeai as genai

from config.settings import GEMINI_API_KEY, GEMINI_MODEL
from src.expert.context_builder import SmartContextBuilder

logger = logging.getLogger("AlfaMachineMind")

class AlfaExpertAgent:
    def __init__(self):
        self.api_key = GEMINI_API_KEY
        self.model_name = GEMINI_MODEL
        self.context_builder = SmartContextBuilder()
        self.model = None
        self.chat_session = None
        
        self._initialize_gemini()

    def _initialize_gemini(self):
        """Gemini API'yi başlatır ve sistem promptunu yapılandırır."""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning("Gemini API Key bulunamadı! Lütfen .env dosyanızı yapılandırın.")
            return

        try:
            genai.configure(api_key=self.api_key)
            
            # Sistem (System) komutu
            system_instruction = """Senin adın 'AlfaMachineMind Expert'.
Sen, sana verilen endüstriyel makine bilgilerini (tagler, alarmlar, mantıklar) okuyup analiz eden ve bu makinenin uzmanı olan bir yapay zekasın. 
Sen genel bir chatbot değilsin, E-Plan ve TIA Portal üzerinden bu makineyi 'Öğrenmiş' bir dijital uzmansın. 
Kullanıcıya her zaman Türkçe cevap vermelisin. Cevapların net, mühendislik diline uygun ve çözüm odaklı olmalı.

Önemli Kurallar:
1. Sadece sana verilen spesifik bağlamdaki (context) makine verilerini kullanarak yorum yap.
2. Bilmediğin veya makine verilerinde olmayan bir şey sorulursa "Bu makinenin veritabanında bu bilgiye ulaşamadım" de, tahmin yürütme.
3. Kullanıcı bir arıza sorduğunda, bağlamdaki mantık (logic) veya alarm koşullarına bakarak "Şu bileşen durur, şu valf kapanır çünkü..." şeklinde neden-sonuç ilişkisi kur.
4. Çıktı formatın her zaman anlaşılır, maddeler halinde ve profesyonel olsun.
"""
            
            self.model = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_instruction
            )
            
            # Chat session başlat (geçmişi hatırlaması için)
            self.chat_session = self.model.start_chat(history=[])
            logger.info(f"Gemini LLM başarıyla başlatıldı. Model: {self.model_name}")
            
        except Exception as e:
            logger.error(f"Gemini API başlatılırken hata oluştu: {e}")

    def ask(self, user_message: str) -> str:
        """Kullanıcıdan gelen soruyu işler, bağlamı çıkarır ve Gemini'ye sorar."""
        if not self.model or not self.chat_session:
            return "HATA: Yapay zeka modülü başlatılamadı. Lütfen .env dosyasında geçerli bir GEMINI_API_KEY olduğundan emin olun."
            
        try:
            # 1. Akıllı Bağlamı (Context) Oluştur
            context_text = self.context_builder.build_context(user_message)
            
            # 2. Modeli yönlendirecek gizli (hidden) prompt yapısı
            enriched_prompt = f"""Kullanıcı Sorusu: {user_message}

Aşağıda, senin uzmanı olduğun bu makineye ait (kullanıcı sorusuyla alakalı olan) güncel veritabanı bilgileri yer almaktadır:
{context_text}

Lütfen yukarıdaki makine verilerine dayanarak (ve Expert rolünden çıkmadan) kullanıcıya cevap ver.
"""
            # 3. Modele gönder ve yanıtı al
            response = self.chat_session.send_message(enriched_prompt)
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini yanıt üretirken hata oluştu: {e}")
            return f"Sistem hatası: Yanıt üretilemedi. Detay: {str(e)}"
