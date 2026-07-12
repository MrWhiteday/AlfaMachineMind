"""
AlfaMachineMind — Commissioning (Öğrenme) Arayüzü
Kullanıcının TIA Portal ve E-Plan verilerini yükleyerek sistemi eğitmesini sağlar.
"""
import sys
import shutil
import logging
from pathlib import Path
import gradio as gr

# Proje kök dizinini Python path'ine ekle
PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import (
    TIA_PORTAL_DIR,
    TIA_TAGS_FILENAME,
    TIA_ALARM_FILENAME,
    TIA_PROGRAM_BLOCKS_DIR,
    DOCUMENTS_DIR,
    DEFAULT_OUTPUT_DIR
)
from src.main import run_commissioning

logger = logging.getLogger("AlfaMachineMind.CommissioningUI")

# Özel veri yükleme dizini
UPLOAD_DIR = PROJECT_ROOT / "upload_data"


def process_commissioning(tag_file, alarm_file, block_files, docs_files, machine_principle, field_notes, docx_files):
    """
    Kullanıcının yüklediği dosyaları doğru hiyerarşiye yerleştirir ve öğrenme sürecini başlatır.
    """
    try:
        # Eski verileri temizle
        if UPLOAD_DIR.exists():
            shutil.rmtree(UPLOAD_DIR)
        
        # Klasörleri oluştur
        tia_dir = UPLOAD_DIR / TIA_PORTAL_DIR
        blocks_dir = tia_dir / TIA_PROGRAM_BLOCKS_DIR
        docs_dir = UPLOAD_DIR / DOCUMENTS_DIR
        
        tia_dir.mkdir(parents=True, exist_ok=True)
        blocks_dir.mkdir(parents=True, exist_ok=True)
        docs_dir.mkdir(parents=True, exist_ok=True)

        info_messages = []

        # Tag Dosyası
        if tag_file is not None:
            ext = Path(tag_file.name).suffix
            shutil.copy(tag_file.name, tia_dir / f"plc_tags{ext}")
            info_messages.append("✅ Tag listesi yüklendi.")
        else:
            info_messages.append("⚠️ Tag listesi boş bırakıldı.")

        # Alarm Dosyası
        if alarm_file is not None:
            ext = Path(alarm_file.name).suffix
            shutil.copy(alarm_file.name, tia_dir / f"alarm_table{ext}")
            info_messages.append("✅ Alarm tablosu yüklendi.")
        else:
            info_messages.append("⚠️ Alarm tablosu boş bırakıldı.")

        # Program Blokları
        if block_files is not None:
            for bf in block_files:
                dest = blocks_dir / Path(bf.name).name
                shutil.copy(bf.name, dest)
            info_messages.append(f"✅ {len(block_files)} adet program bloğu yüklendi.")
        else:
            info_messages.append("⚠️ Program blokları boş bırakıldı.")

        # Dokümanlar
        if docs_files is not None:
            for df in docs_files:
                dest = docs_dir / Path(df.name).name
                shutil.copy(df.name, dest)
            info_messages.append(f"✅ {len(docs_files)} adet doküman yüklendi.")
        else:
            info_messages.append("⚠️ Doküman/PDF boş bırakıldı.")

        # Word (DOCX) Dosyaları
        if docx_files is not None:
            for df in docx_files:
                dest = docs_dir / Path(df.name).name
                shutil.copy(df.name, dest)
            info_messages.append(f"✅ {len(docx_files)} adet Word (.docx) belgesi yüklendi.")

        # Öğrenmeyi Başlat
        DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        info_text = "\n".join(info_messages) + "\n\nMakine Öğrenimi Başlıyor...\nLütfen terminal/konsol ekranındaki logları takip edin."
        
        try:
            # Öğrenme fonksiyonunu çağır (main.py içerisindeki)
            run_commissioning(UPLOAD_DIR, DEFAULT_OUTPUT_DIR, machine_principle, field_notes)
            result_msg = f"{info_text}\n\n🎉 ÖĞRENME BAŞARIYLA TAMAMLANDI! \nÇıktılar {DEFAULT_OUTPUT_DIR.name}/ dizinine kaydedildi."
            return result_msg
        except Exception as e:
            return f"{info_text}\n\n❌ ÖĞRENME SIRASINDA HATA: {str(e)}"

    except Exception as e:
        return f"Dosya işleme hatası: {str(e)}"


def main():
    theme = gr.themes.Soft(primary_hue="emerald", neutral_hue="slate")

    with gr.Blocks(title="AlfaMachineMind Commissioning") as app:
        gr.Markdown(
            """
            # ⚙️ AlfaMachineMind - Makine Öğretme (Commissioning)
            Bu arayüz üzerinden makinenizin TIA Portal ve E-Plan proje çıktılarını ayrı ayrı yükleyerek Expert Chatbot'u eğitebilirsiniz.  
            *İstemediğiniz bölümleri boş bırakabilirsiniz. Sistem boş bırakılan modüllerin yokluğunu anlayacaktır.*
            """
        )

        with gr.Row():
            with gr.Column():
                gr.Markdown("### 1. TIA Portal Verileri")
                tag_input = gr.File(label="🏷️ PLC Tag Tablosu (plc_tags.xml / csv)")
                alarm_input = gr.File(label="🚨 Alarm Tablosu (alarm_table.xml / csv)")
                block_inputs = gr.File(label="🧠 Program Blokları (Çoklu Seçim)", file_count="multiple")
                
            with gr.Column():
                gr.Markdown("### 2. Dokümantasyon Verileri")
                docs_inputs = gr.File(label="📄 E-Plan / IO Listeleri (PDF, CSV, XLSX)", file_count="multiple")
                
            with gr.Column():
                gr.Markdown("### 3. Ekstra Makine Bilgileri (Opsiyonel)")
                machine_principle_input = gr.Textbox(label="Makine Genel Çalışma Prensibi", lines=3, placeholder="Bu makine ne iş yapar? Ana akış nasıldır?")
                field_notes_input = gr.Textbox(label="Saha Notları & Tecrübeler", lines=3, placeholder="Kronik sorunlar, temizlenmesi gereken yerler, operatör tavsiyeleri vb.")
                docx_inputs = gr.File(label="📄 Uzun Anlatımlar (Word .docx Yükle)", file_count="multiple", file_types=[".docx"])
                
                gr.Markdown("### 4. İşlem")
                submit_btn = gr.Button("🧠 Öğrenmeyi Başlat", variant="primary")
                
                output_text = gr.Textbox(label="Sonuç Logları", lines=10, interactive=False)

        submit_btn.click(
            fn=process_commissioning,
            inputs=[tag_input, alarm_input, block_inputs, docs_inputs, machine_principle_input, field_notes_input, docx_inputs],
            outputs=output_text
        )

    logger.info("Commissioning UI başlatılıyor (http://localhost:7861)...")
    app.launch(server_name="0.0.0.0", server_port=7861, theme=theme)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
