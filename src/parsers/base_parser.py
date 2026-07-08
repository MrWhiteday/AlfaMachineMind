"""
AlfaMachineMind — Base Parser
Tüm parser'ların uyguladığı ortak arayüz.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
import logging

logger = logging.getLogger("AlfaMachineMind")


class BaseParser(ABC):
    """Tüm parser'lar bu sınıftan türetilir."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.results: dict[str, Any] = {}
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self._validated = False

    def validate(self) -> bool:
        """Dosyanın var olup olmadığını ve okunabilir olduğunu kontrol eder."""
        if not self.file_path.exists():
            self.errors.append(f"Dosya bulunamadı: {self.file_path}")
            return False
        if not self.file_path.is_file():
            self.errors.append(f"Geçerli bir dosya değil: {self.file_path}")
            return False
        self._validated = True
        return True

    @abstractmethod
    def parse(self) -> dict[str, Any]:
        """Dosyayı ayrıştırır ve sonuçları döndürür."""
        ...

    def get_results(self) -> dict[str, Any]:
        """Parse sonuçlarını döndürür."""
        return self.results

    def get_summary(self) -> dict[str, Any]:
        """Parse özet bilgisini döndürür."""
        return {
            "file": str(self.file_path),
            "parser": self.__class__.__name__,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
        }

    def _add_warning(self, message: str):
        """Uyarı ekler."""
        self.warnings.append(message)
        logger.warning(f"[{self.__class__.__name__}] {message}")

    def _add_error(self, message: str):
        """Hata ekler."""
        self.errors.append(message)
        logger.error(f"[{self.__class__.__name__}] {message}")
