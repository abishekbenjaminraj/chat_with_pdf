import re
from pathlib import Path
from uuid import uuid4

import fitz
from fastapi import UploadFile

from app.core.config import settings


class PDFService:
    @staticmethod
    async def save_upload(file: UploadFile) -> Path:
        safe_name = file.filename or f"document-{uuid4()}.pdf"
        target_path = settings.upload_dir / f"{uuid4()}-{safe_name}"
        content = await file.read()
        target_path.write_bytes(content)
        await file.close()
        return target_path

    @staticmethod
    def extract_pages(pdf_path: Path) -> list[dict[str, int | str]]:
        document = fitz.open(pdf_path)
        pages: list[dict[str, int | str]] = []

        for index, page in enumerate(document, start=1):
            text = page.get_text("text")
            cleaned = PDFService.clean_text(text)
            if cleaned:
                pages.append({"page_number": index, "text": cleaned})

        document.close()
        return pages

    @staticmethod
    def clean_text(text: str) -> str:
        text = text.replace("\x00", " ")
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def chunk_pages(pages: list[dict[str, int | str]]) -> list[dict[str, int | str]]:
        chunks: list[dict[str, int | str]] = []
        chunk_size = settings.chunk_size
        overlap = settings.chunk_overlap

        for page in pages:
            words = str(page["text"]).split()
            start = 0
            while start < len(words):
                end = start + chunk_size
                chunk_text = " ".join(words[start:end]).strip()
                if chunk_text:
                    chunks.append(
                        {
                            "page_number": int(page["page_number"]),
                            "text": chunk_text,
                        }
                    )
                if end >= len(words):
                    break
                start += max(chunk_size - overlap, 1)

        return chunks

