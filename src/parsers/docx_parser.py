"""
AlfaMachineMind — DOCX Parser
Word (.docx) formatındaki makine belgelerini düz metin olarak okur.
"""
from pathlib import Path
from typing import Any
import docx

from src.parsers.base_parser import BaseParser


class DocxParser(BaseParser):
    """Word belgesindeki metinleri okuyan parser."""

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        self.text: str = ""

    def parse(self) -> dict[str, Any]:
        """DOCX dosyasını parse eder."""
        if not self.validate():
            return self.results

        try:
            doc = docx.Document(str(self.file_path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            self.text = "\n".join(paragraphs)
            
        except Exception as e:
            self._add_error(f"DOCX okuma hatası: {e}")

        self.results = {
            "text": self.text,
            "char_count": len(self.text)
        }
        return self.results
