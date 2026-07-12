"""
AlfaMachineMind — Commissioning Ana Akış
Tüm modülleri sırasıyla çalıştırarak makineyi öğrenir.
"""
import sys
import argparse
import logging
from pathlib import Path

# Proje kök dizinini Python path'ine ekle
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import (
    DEFAULT_INPUT_DIR,
    DEFAULT_OUTPUT_DIR,
    TIA_PORTAL_DIR,
    TIA_TAGS_FILENAME,
    TIA_ALARM_FILENAME,
    TIA_PROGRAM_BLOCKS_DIR,
    DOCUMENTS_DIR,
    LOG_LEVEL,
)
from src.parsers.tag_parser import TagParser
from src.parsers.program_parser import ProgramParser
from src.parsers.alarm_parser import AlarmParser
from src.parsers.pdf_analyzer import PDFAnalyzer
from src.analysis.cross_analyzer import CrossAnalyzer
from src.analysis.watch_list_generator import WatchListGenerator
from src.knowledge.model import KnowledgeModel
from src.reporting.console_report import ConsoleReport


# ═══════════════════════════════════════
# Loglama ayarları
# ═══════════════════════════════════════
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("AlfaMachineMind")


def run_commissioning(input_dir: Path, output_dir: Path, machine_principle: str = "", field_notes: str = ""):
    """Commissioning (öğrenme) sürecini çalıştırır."""

    logger.info("=" * 60)
    logger.info("  AlfaMachineMind — Commissioning Başlıyor")
    logger.info("=" * 60)
    logger.info(f"  Giriş dizini: {input_dir}")
    logger.info(f"  Çıkış dizini: {output_dir}")
    logger.info("=" * 60)

    # Dizin kontrolleri
    tia_dir = input_dir / TIA_PORTAL_DIR
    docs_dir = input_dir / DOCUMENTS_DIR

    if not input_dir.exists():
        logger.error(f"Giriş dizini bulunamadı: {input_dir}")
        sys.exit(1)

    # ═══════════════════════════════════════
    # ADIM 1: Tag Tablosu Parse
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 1: Tag Tablosu Ayrıştırılıyor...")
    logger.info("─" * 40)

    tag_results = {"tags": [], "summary": {}}
    
    # plc_tags.* dosyasını bul (xml, csv, xlsx vb.)
    tags_files = list(tia_dir.glob("plc_tags.*"))
    tags_file = tags_files[0] if tags_files else (tia_dir / "plc_tags.xml")

    if tags_file.exists():
        tag_parser = TagParser(tags_file)
        tag_results = tag_parser.parse()
        tag_count = len(tag_results.get("tags", []))
        logger.info(f"  ✅ {tag_count} tag ayrıştırıldı.")

        # Tag özetini göster
        summary = tag_results.get("summary", {})
        logger.info(f"     Giriş: {summary.get('input_count', 0)}, "
                     f"Çıkış: {summary.get('output_count', 0)}, "
                     f"Memory: {summary.get('memory_count', 0)}")
    else:
        logger.warning(f"  ⚠️ Tag tablosu bulunamadı: {tags_file}")

    # ═══════════════════════════════════════
    # ADIM 2: Program Blokları Parse
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 2: Program Blokları Ayrıştırılıyor...")
    logger.info("─" * 40)

    all_blocks = []
    blocks_dir = tia_dir / TIA_PROGRAM_BLOCKS_DIR

    if blocks_dir.exists() and blocks_dir.is_dir():
        xml_files = sorted(blocks_dir.glob("*.xml"))
        for xml_file in xml_files:
            logger.info(f"  📄 {xml_file.name} ayrıştırılıyor...")
            parser = ProgramParser(xml_file)
            result = parser.parse()

            blocks = result.get("blocks", [])
            all_blocks.extend(blocks)

            for block in blocks:
                logger.info(f"     ✅ {block['block_type']} — {block['name']} "
                             f"({block.get('network_count', 0)} network, "
                             f"{len(block.get('all_referenced_tags', []))} tag referansı)")
    else:
        logger.warning(f"  ⚠️ Program blokları dizini bulunamadı: {blocks_dir}")

    # ═══════════════════════════════════════
    # ADIM 3: Alarm Tablosu Parse
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 3: Alarm Tablosu Ayrıştırılıyor...")
    logger.info("─" * 40)

    alarm_results = {"alarms": [], "summary": {}}
    
    alarm_files = list(tia_dir.glob("alarm_table.*"))
    alarm_file = alarm_files[0] if alarm_files else (tia_dir / "alarm_table.xml")

    if alarm_file.exists():
        alarm_parser = AlarmParser(alarm_file)
        alarm_results = alarm_parser.parse()
        alarm_count = len(alarm_results.get("alarms", []))
        logger.info(f"  ✅ {alarm_count} alarm tanımı ayrıştırıldı.")
    else:
        logger.warning(f"  ⚠️ Alarm tablosu bulunamadı: {alarm_file}")

    # ═══════════════════════════════════════
    # ADIM 4: Doküman Analizi
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 4: Dokümanlar Analiz Ediliyor...")
    logger.info("─" * 40)

    io_entries = []

    if docs_dir.exists() and docs_dir.is_dir():
        doc_files = list(docs_dir.glob("*.*"))
        supported_ext = {".pdf", ".csv", ".xlsx", ".xls"}

        for doc_file in doc_files:
            if doc_file.suffix.lower() in supported_ext:
                logger.info(f"  📄 {doc_file.name} analiz ediliyor...")
                analyzer = PDFAnalyzer(doc_file)
                result = analyzer.parse()

                entries = result.get("io_entries", [])
                io_entries.extend(entries)

                summary = result.get("summary", {})
                logger.info(f"     ✅ {summary.get('io_entry_count', 0)} IO girdi tespit edildi.")
            elif doc_file.suffix.lower() == ".docx":
                logger.info(f"  📄 {doc_file.name} (Word) analiz ediliyor...")
                from src.parsers.docx_parser import DocxParser
                docx_parser = DocxParser(doc_file)
                res = docx_parser.parse()
                text = res.get("text", "")
                if text:
                    field_notes += f"\n\n--- [Ek Doküman: {doc_file.name}] ---\n{text}"
                    logger.info(f"     ✅ Word belgesi saha notlarına eklendi ({res.get('char_count', 0)} karakter).")
    else:
        logger.warning(f"  ⚠️ Doküman dizini bulunamadı: {docs_dir}")

    # ═══════════════════════════════════════
    # ADIM 5: Çapraz Analiz
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 5: Çapraz Analiz Yapılıyor...")
    logger.info("─" * 40)

    cross_analyzer = CrossAnalyzer()
    cross_analyzer.load_data(
        tags=tag_results.get("tags", []),
        blocks=all_blocks,
        alarms=alarm_results.get("alarms", []),
        io_entries=io_entries,
    )
    cross_results = cross_analyzer.analyze()

    components = cross_results.get("components", [])
    relationships = cross_results.get("relationships", [])
    issues = cross_results.get("issues", [])

    logger.info(f"  ✅ {len(components)} bileşen tespit edildi.")
    logger.info(f"  ✅ {len(relationships)} ilişki kuruldu.")
    logger.info(f"  ⚠️ {len(issues)} sorun/uyarı tespit edildi.")

    # ═══════════════════════════════════════
    # ADIM 6: Knowledge Model Oluşturma
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 6: Bilgi Modeli Oluşturuluyor...")
    logger.info("─" * 40)

    knowledge = KnowledgeModel(output_dir)
    knowledge.initialize()

    # Verileri yükle
    knowledge.load_tags(tag_results.get("tags", []))
    knowledge.load_alarms(alarm_results.get("alarms", []))
    knowledge.load_components(components)
    knowledge.load_relationships(relationships)

    for block in all_blocks:
        knowledge.load_program_block(block)

    if machine_principle:
        knowledge.db.set_machine_info("machine_principle", machine_principle)
    if field_notes:
        knowledge.db.set_machine_info("field_notes", field_notes)

    logger.info("  ✅ Bilgi modeli veritabanına yüklendi.")

    # ═══════════════════════════════════════
    # ADIM 7: Watch List Oluşturma
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 7: Watch List Oluşturuluyor...")
    logger.info("─" * 40)

    watch_generator = WatchListGenerator()
    watch_generator.load_data(
        tags=tag_results.get("tags", []),
        control_chains=knowledge.db.get_all_control_chains(),
        alarms=alarm_results.get("alarms", []),
    )
    watch_list = watch_generator.generate()
    watch_summary = watch_generator.get_summary()

    # Watch list'i modele yükle
    knowledge.load_watch_list(watch_list)

    logger.info(f"  ✅ {len(watch_list)} tag izleme listesine eklendi.")
    logger.info(f"     Kritik: {watch_summary.get('by_priority', {}).get('critical', 0)}, "
                 f"Önemli: {watch_summary.get('by_priority', {}).get('important', 0)}, "
                 f"Normal: {watch_summary.get('by_priority', {}).get('normal', 0)}")

    # ═══════════════════════════════════════
    # ADIM 8: JSON Export
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 8: Bilgi Modeli Export Ediliyor...")
    logger.info("─" * 40)

    json_path = knowledge.export_to_json()
    logger.info(f"  ✅ JSON model oluşturuldu: {json_path}")

    # ═══════════════════════════════════════
    # ADIM 9: Konsol Raporu
    # ═══════════════════════════════════════
    logger.info("─" * 40)
    logger.info("ADIM 9: Rapor Oluşturuluyor...")
    logger.info("─" * 40)
    print()  # Log ile rapor arası boşluk

    # Block summary oluştur
    block_summary = {
        "total_blocks": len(all_blocks),
        "block_types": {b["block_type"]: b["name"] for b in all_blocks},
        "total_networks": sum(b.get("network_count", 0) for b in all_blocks),
    }

    report = ConsoleReport()
    report.load_data(
        tag_summary=tag_results.get("summary", {}),
        block_summary=block_summary,
        alarm_summary=alarm_results.get("summary", {}),
        components=components,
        control_chains=knowledge.db.get_all_control_chains(),
        watch_list=watch_list,
        watch_summary=watch_summary,
        issues=issues,
        statistics=knowledge.db.get_statistics(),
    )
    report.print_full_report()

    # Temizlik
    knowledge.close()

    logger.info("")
    logger.info("✅ Commissioning tamamlandı!")


def main():
    """Ana giriş noktası."""
    parser = argparse.ArgumentParser(
        description="AlfaMachineMind — Commissioning (Öğrenme) Modülü",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Kullanım örnekleri:
  python src/main.py                          # Varsayılan test verileriyle çalıştır
  python src/main.py --input proje_verileri/  # Özel dizinden oku
  python src/main.py --output sonuclar/       # Özel çıktı dizini
        """,
    )
    parser.add_argument(
        "--input", "-i",
        type=str,
        default=str(DEFAULT_INPUT_DIR),
        help="Giriş veri dizini (TIA Portal export'ları ve dokümanlar)",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=str(DEFAULT_OUTPUT_DIR),
        help="Çıktı dizini (veritabanı ve JSON dosyaları)",
    )

    args = parser.parse_args()

    input_dir = Path(args.input).resolve()
    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    run_commissioning(input_dir, output_dir)


if __name__ == "__main__":
    main()
