import logging
import json
import csv
from io import StringIO, BytesIO
from typing import Optional

logger = logging.getLogger("infrastructure.file_parser")


class FileParserFactory:
    """Factory for creating appropriate file parser based on file type."""

    @staticmethod
    def get_parser(file_type: str):
        parsers = {
            "pdf": PDFParser(),
            "docx": DOCXParser(),
            "txt": TXTParser(),
            "csv": CSVParser(),
        }
        if file_type.lower() not in parsers:
            raise ValueError(f"Unsupported file type: {file_type}")
        return parsers[file_type.lower()]


class BaseParser:
    """Base parser interface."""

    def parse(self, content: bytes) -> str:
        raise NotImplementedError


class PDFParser(BaseParser):
    """Parse PDF files."""

    def parse(self, content: bytes) -> str:
        try:
            import PyPDF2

            reader = PyPDF2.PdfReader(BytesIO(content))
            text = ""
            for page in reader.pages:
                text += page.extract_text()
            return text.strip()
        except Exception as e:
            logger.error(f"PDF parsing error: {e}")
            raise


class DOCXParser(BaseParser):
    """Parse DOCX files."""

    def parse(self, content: bytes) -> str:
        try:
            from docx import Document

            doc = Document(BytesIO(content))
            text = "\n".join([para.text for para in doc.paragraphs])
            return text.strip()
        except Exception as e:
            logger.error(f"DOCX parsing error: {e}")
            raise


class TXTParser(BaseParser):
    """Parse TXT files."""

    def parse(self, content: bytes) -> str:
        try:
            return content.decode("utf-8").strip()
        except Exception as e:
            logger.error(f"TXT parsing error: {e}")
            raise


class CSVParser(BaseParser):
    """Parse CSV files."""

    def parse(self, content: bytes) -> str:
        try:
            text_stream = StringIO(content.decode("utf-8"))
            reader = csv.DictReader(text_stream)
            lines = []
            for row in reader:
                lines.append(json.dumps(row))
            return "\n".join(lines).strip()
        except Exception as e:
            logger.error(f"CSV parsing error: {e}")
            raise
