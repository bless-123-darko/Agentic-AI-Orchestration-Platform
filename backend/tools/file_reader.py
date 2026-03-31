import os
from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from core.config import settings


class FileReaderInput(BaseModel):
    file_path: str = Field(description="Path relative to uploads dir, e.g. doc.pdf")


def _safe_path(rel: str) -> Path:
    base = Path(settings.UPLOADS_DIR)
    path = (base / rel).resolve()
    if not str(path).startswith(str(base.resolve())):
        raise ValueError("Path outside uploads directory")
    return path


def _read_pdf(path: Path) -> str:
    from PyPDF2 import PdfReader
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _read_docx(path: Path) -> str:
    from docx import Document
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs)


def _read_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _read_csv(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


class FileReaderTool(BaseTool):
    name = "file_reader"
    description = "Read text from uploaded file. Supports PDF, DOCX, TXT, CSV. Path is relative to uploads."
    args_schema = FileReaderInput

    def _run(self, file_path: str) -> str:
        path = _safe_path(file_path)
        if not path.exists():
            return f"File not found: {file_path}"
        suf = path.suffix.lower()
        if suf == ".pdf":
            return _read_pdf(path)
        if suf in (".docx", ".doc"):
            return _read_docx(path)
        if suf == ".csv" or "csv" in path.name:
            return _read_csv(path)
        return _read_txt(path)
