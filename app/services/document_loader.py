from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

from app.core.config import Settings


@dataclass
class LoadedDocument:
    filename: str
    file_type: str
    mime_type: str | None
    text: str
    page_count: int | None = None
    ocr_used: bool = False
    warnings: list[str] = field(default_factory=list)


class DocumentLoader:
    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
    TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".xml", ".html"}

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def load(self, file_bytes: bytes, filename: str, mime_type: str | None = None) -> LoadedDocument:
        extension = Path(filename).suffix.lower()
        if extension == ".pdf":
            return self._load_pdf(file_bytes, filename, mime_type)
        if extension in self.IMAGE_EXTENSIONS or (mime_type or "").startswith("image/"):
            return self._load_image(file_bytes, filename, mime_type, extension)
        if extension in self.TEXT_EXTENSIONS or (mime_type or "").startswith("text/"):
            text, warning = self._decode_text(file_bytes)
            warnings = [warning] if warning else []
            return LoadedDocument(filename, extension or "text", mime_type, text, warnings=warnings)

        text, warning = self._decode_text(file_bytes)
        warnings = [f"Unsupported extension '{extension or 'unknown'}'; attempted text decode."]
        if warning:
            warnings.append(warning)
        return LoadedDocument(filename, extension or "unknown", mime_type, text, warnings=warnings)

    def _load_pdf(self, file_bytes: bytes, filename: str, mime_type: str | None) -> LoadedDocument:
        warnings: list[str] = []
        text = ""
        page_count: int | None = None

        try:
            import pdfplumber

            with pdfplumber.open(BytesIO(file_bytes)) as pdf:
                page_count = len(pdf.pages)
                page_text = [(page.extract_text() or "") for page in pdf.pages]
                text = "\n\n".join(page_text).strip()
        except Exception as exc:
            warnings.append(f"pdfplumber extraction failed: {exc}")

        if not text:
            try:
                from pypdf import PdfReader

                reader = PdfReader(BytesIO(file_bytes))
                page_count = len(reader.pages)
                text = "\n\n".join((page.extract_text() or "") for page in reader.pages).strip()
            except Exception as exc:
                warnings.append(f"pypdf extraction failed: {exc}")

        ocr_used = False
        if self.settings.ocr_enabled and len(text.strip()) < self.settings.min_pdf_text_chars:
            ocr_text, ocr_warnings = self._ocr_pdf(file_bytes)
            warnings.extend(ocr_warnings)
            if ocr_text.strip():
                text = f"{text}\n\n{ocr_text}".strip()
                ocr_used = True

        if not text.strip():
            warnings.append("No text was extracted from the PDF.")

        return LoadedDocument(
            filename=filename,
            file_type=".pdf",
            mime_type=mime_type,
            text=text,
            page_count=page_count,
            ocr_used=ocr_used,
            warnings=warnings,
        )

    def _load_image(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str | None,
        extension: str,
    ) -> LoadedDocument:
        warnings: list[str] = []
        text = ""
        ocr_used = False

        if not self.settings.ocr_enabled:
            warnings.append("OCR is disabled; image text was not extracted.")
        else:
            try:
                from PIL import Image
                import pytesseract

                image = Image.open(BytesIO(file_bytes))
                text = pytesseract.image_to_string(image).strip()
                ocr_used = True
            except Exception as exc:
                warnings.append(f"Image OCR failed: {exc}")

        if not text.strip():
            warnings.append("No text was extracted from the image.")

        return LoadedDocument(
            filename=filename,
            file_type=extension or "image",
            mime_type=mime_type,
            text=text,
            page_count=1,
            ocr_used=ocr_used,
            warnings=warnings,
        )

    def _ocr_pdf(self, file_bytes: bytes) -> tuple[str, list[str]]:
        warnings: list[str] = []
        texts: list[str] = []
        try:
            import pypdfium2 as pdfium
            import pytesseract

            pdf = pdfium.PdfDocument(file_bytes)
            page_limit = min(len(pdf), self.settings.max_pages_ocr)
            for page_index in range(page_limit):
                page = pdf[page_index]
                bitmap = page.render(scale=2).to_pil()
                page_text = pytesseract.image_to_string(bitmap).strip()
                if page_text:
                    texts.append(f"[page {page_index + 1}]\n{page_text}")
            if len(pdf) > page_limit:
                warnings.append(f"OCR limited to first {page_limit} pages.")
        except Exception as exc:
            warnings.append(f"PDF OCR failed: {exc}")
        return "\n\n".join(texts), warnings

    @staticmethod
    def _decode_text(file_bytes: bytes) -> tuple[str, str | None]:
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                return file_bytes.decode(encoding).strip(), None
            except UnicodeDecodeError:
                continue
        return file_bytes.decode("utf-8", errors="ignore").strip(), "Text was decoded with replacement."
