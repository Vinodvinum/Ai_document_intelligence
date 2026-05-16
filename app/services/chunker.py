from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class TextChunk:
    index: int
    text: str


class DocumentChunker:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def split(self, text: str) -> list[TextChunk]:
        normalized = "\n".join(line.rstrip() for line in text.splitlines()).strip()
        if not normalized:
            return []

        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter

            splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
                separators=["\n\n", "\n", ". ", " ", ""],
            )
            chunks = splitter.split_text(normalized)
        except Exception:
            chunks = self._simple_split(normalized)

        return [TextChunk(index=index, text=chunk.strip()) for index, chunk in enumerate(chunks) if chunk.strip()]

    def _simple_split(self, text: str) -> list[str]:
        chunks: list[str] = []
        start = 0
        size = self.settings.chunk_size
        overlap = min(self.settings.chunk_overlap, size // 2)
        while start < len(text):
            end = min(start + size, len(text))
            chunks.append(text[start:end])
            if end == len(text):
                break
            start = max(end - overlap, start + 1)
        return chunks
