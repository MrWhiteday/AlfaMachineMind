"""
AlfaMachineMind — PDF Doküman Analiz Modülü
PDF dosyalarından metin ve tablo çıkarır.
IO listeleri, bileşen listeleri gibi yapısal bilgiyi tespit eder.
"""
import csv
from pathlib import Path
from typing import Any

from src.parsers.base_parser import BaseParser


class PDFAnalyzer(BaseParser):
    """PDF ve CSV dokümanlarını analiz eder."""

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        self.extracted_text: str = ""
        self.tables: list[list[list[str]]] = []
        self.io_entries: list[dict[str, str]] = []
        self.metadata: dict[str, str] = {}

    def parse(self) -> dict[str, Any]:
        """Dokümanı parse eder."""
        if not self.validate():
            return self.results

        suffix = self.file_path.suffix.lower()
        if suffix == ".pdf":
            self._parse_pdf()
        elif suffix == ".csv":
            self._parse_csv()
        elif suffix in (".xlsx", ".xls"):
            self._parse_excel()
        else:
            self._add_error(f"Desteklenmeyen dosya formatı: {suffix}")
            return self.results

        self.results = {
            "text": self.extracted_text,
            "tables": self.tables,
            "io_entries": self.io_entries,
            "metadata": self.metadata,
            "summary": self._generate_summary(),
        }
        return self.results

    def _parse_pdf(self):
        """PDF dosyasını ayrıştırır."""
        try:
            import pdfplumber
        except ImportError:
            self._add_warning("pdfplumber yüklü değil. PDF analizi atlanıyor. 'pip install pdfplumber' ile yükleyebilirsiniz.")
            return

        try:
            with pdfplumber.open(str(self.file_path)) as pdf:
                self.metadata = {
                    "page_count": str(len(pdf.pages)),
                    "filename": self.file_path.name,
                }

                all_text = []
                for page_num, page in enumerate(pdf.pages, 1):
                    # Metin çıkarma
                    text = page.extract_text()
                    if text:
                        all_text.append(f"--- Sayfa {page_num} ---\n{text}")

                    # Tablo çıkarma
                    tables = page.extract_tables()
                    for table in tables:
                        if table:
                            self.tables.append(table)

                self.extracted_text = "\n\n".join(all_text)

                # IO listesi formatını tespit et
                self._detect_io_entries()

        except Exception as e:
            self._add_error(f"PDF okuma hatası: {e}")

    def _parse_csv(self):
        """CSV dosyasını ayrıştırır (IO listesi formatında)."""
        try:
            # Encoding'i tespit et
            encodings = ["utf-8-sig", "utf-8", "cp1254", "iso-8859-9", "latin-1"]
            content = None

            for enc in encodings:
                try:
                    with open(self.file_path, "r", encoding=enc) as f:
                        content = f.read()
                    break
                except (UnicodeDecodeError, UnicodeError):
                    continue

            if content is None:
                self._add_error("CSV dosyası okunamadı (encoding sorunu).")
                return

            # CSV olarak parse et
            lines = content.strip().split("\n")
            if not lines:
                self._add_warning("CSV dosyası boş.")
                return

            reader = csv.DictReader(lines)
            self.metadata = {
                "filename": self.file_path.name,
                "columns": list(reader.fieldnames) if reader.fieldnames else [],
                "row_count": "0",
            }

            row_count = 0
            for row in reader:
                row_count += 1
                # IO listesi olarak yorumla
                entry = {}
                for key, value in row.items():
                    if key and value:
                        entry[key.strip()] = value.strip()
                if entry:
                    self.io_entries.append(entry)

            self.metadata["row_count"] = str(row_count)
            self.extracted_text = content

        except Exception as e:
            self._add_error(f"CSV okuma hatası: {e}")

    def _parse_excel(self):
        """Excel dosyasını ayrıştırır."""
        try:
            import openpyxl
        except ImportError:
            self._add_warning("openpyxl yüklü değil. Excel analizi atlanıyor.")
            return

        try:
            wb = openpyxl.load_workbook(str(self.file_path), data_only=True)
            self.metadata = {
                "filename": self.file_path.name,
                "sheet_count": str(len(wb.sheetnames)),
                "sheets": wb.sheetnames,
            }

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                table = []
                for row in ws.iter_rows(values_only=True):
                    table.append([str(cell) if cell is not None else "" for cell in row])
                if table:
                    self.tables.append(table)

            wb.close()
        except Exception as e:
            self._add_error(f"Excel okuma hatası: {e}")

    def _detect_io_entries(self):
        """Metin ve tablolardan IO listesi formatını tespit eder."""
        if not self.tables:
            return

        # Tablolardaki başlıkları kontrol et
        io_keywords = {"adres", "address", "tag", "i/o", "giriş", "çıkış",
                       "input", "output", "%i", "%q", "%m"}

        for table in self.tables:
            if not table or len(table) < 2:
                continue

            # İlk satır başlık mı kontrol et
            header = [str(cell).lower().strip() for cell in table[0] if cell]
            is_io_table = any(kw in h for h in header for kw in io_keywords)

            if is_io_table:
                # IO tablosu olarak yorumla
                header_clean = [str(cell).strip() for cell in table[0] if cell]
                for row in table[1:]:
                    if row and any(cell for cell in row):
                        entry = {}
                        for i, cell in enumerate(row):
                            if i < len(header_clean) and cell:
                                entry[header_clean[i]] = str(cell).strip()
                        if entry:
                            self.io_entries.append(entry)

    def _generate_summary(self) -> dict[str, Any]:
        """Doküman analiz özeti."""
        return {
            "filename": self.file_path.name,
            "file_type": self.file_path.suffix,
            "text_length": len(self.extracted_text),
            "table_count": len(self.tables),
            "io_entry_count": len(self.io_entries),
            "has_io_data": len(self.io_entries) > 0,
        }

    def get_io_entries(self) -> list[dict[str, str]]:
        """Tespit edilen IO girdilerini döndürür."""
        return self.io_entries
