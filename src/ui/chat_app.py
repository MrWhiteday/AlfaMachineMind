"""
AlfaMachineMind — Expert Web Arayüzü (Gradio)
"""
import sys
from pathlib import Path
import logging

# Proje kök dizinini Python path'ine ekle
PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

import gradio as gr
from src.expert.llm_agent import AlfaExpertAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AlfaMachineMind.UI")

def main():
    logger.info("AlfaMachineMind Expert başlatılıyor...")
    
    # AI Ajanını başlat
    agent = AlfaExpertAgent()
    
    def chat_response(message, history):
        """Gradio sohbet fonksiyonu."""
        if not agent.api_key or agent.api_key == "your_gemini_api_key_here":
            return "⚠️ **Uyarı:** Lütfen ana dizindeki `.env` dosyasına gerçek bir `GEMINI_API_KEY` giriniz."
            
        try:
            return agent.ask(message)
        except Exception as e:
            return f"❌ Hata: {str(e)}"

    # Web Arayüzü Tasarımı
    theme = gr.themes.Soft(
        primary_hue="blue", 
        neutral_hue="slate"
    )

    with gr.Blocks(title="AlfaMachineMind Expert") as app:
        gr.Markdown(
            """
            # 🤖 AlfaMachineMind Expert
            Endüstriyel sisteminiz için eğitilmiş dijital makine uzmanı.
            *Arızaları sorun, mantığı sorun veya sistem durumunu değerlendirmesini isteyin.*
            """
        )
        
        chatbot = gr.ChatInterface(
            fn=chat_response,
            examples=[
                "Makine genel olarak nelerden oluşuyor, kısaca özetler misin?",
                "Konveyör 1 bitiş sensörü (Sensor_Conv1_End) arızalandı, sistem nasıl tepki verir?",
                "Sistemdeki Acil Stop (E-Stop) butonlarından birine basarsam hangi motorlar veya valfler durur?",
                "Hava basıncı (Air_Pressure_OK) düşerse Pnömatik sistemler çalışır mı?"
            ]
        )

        gr.Markdown(
            """
            <div style="text-align: center; color: gray; font-size: 12px; margin-top: 20px;">
                AlfaMachineMind v1.0 - Gemini Powered ⚡
            </div>
            """
        )

    logger.info("Web arayüzü başlatılıyor (http://localhost:7860)...")
    app.launch(server_name="0.0.0.0", server_port=7860)


if __name__ == "__main__":
    main()
