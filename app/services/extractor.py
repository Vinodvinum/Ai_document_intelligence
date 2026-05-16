from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass

from app.core.config import Settings
from app.schemas import (
    BatchExtractionResponse,
    DocumentMetadata,
    ExtractedDocument,
    ExtractionFailure,
    ExtractionLLMResponse,
    REQUIRED_FIELDS,
    RequestedDocumentType,
)
from app.services.chunker import DocumentChunker
from app.services.confidence import compute_overall_confidence, field_confidence_map, normalize_fields
from app.services.document_loader import DocumentLoader
from app.services.llm import BaseLLMProvider, LLMProviderError, RuleBasedProvider, create_llm_provider
from app.services.rule_engine import RuleEngine
from app.services.validation import SchemaValidator

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class InputDocument:
    content: bytes
    filename: str
    mime_type: str | None = None


class DocumentExtractor:
    def __init__(
        self,
        settings: Settings,
        loader: DocumentLoader | None = None,
        chunker: DocumentChunker | None = None,
        provider: BaseLLMProvider | None = None,
        rules: RuleEngine | None = None,
        validator: SchemaValidator | None = None,
    ) -> None:
        self.settings = settings
        self.loader = loader or DocumentLoader(settings)
        self.chunker = chunker or DocumentChunker(settings)
        self.provider = provider or create_llm_provider(settings)
        self.rules = rules or RuleEngine()
        self.validator = validator or SchemaValidator()

    def extract_file(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str | None = None,
        requested_type: RequestedDocumentType = "auto",
    ) -> ExtractedDocument:
        trace_id = str(uuid.uuid4())
        start_time = time.perf_counter()
        warnings: list[str] = []

        logger.info(
            "Starting document extraction",
            extra={"trace_id": trace_id, "document_filename": filename, "document_type": requested_type},
        )

        loaded = self.loader.load(file_bytes, filename, mime_type)
        warnings.extend(loaded.warnings)
        chunks = self.chunker.split(loaded.text)
        if not chunks:
            warnings.append("Document produced no text chunks; only fallback metadata is available.")

        raw_response = self._extract_with_retry(requested_type, chunks, trace_id, filename, warnings)
        llm_response = ExtractionLLMResponse.model_validate(raw_response)
        document_type = self.rules.detect_document_type(
            loaded.text,
            requested_type,
            llm_response.document_type,
        )

        fields = normalize_fields(llm_response.fields)
        fields = self.rules.apply(document_type, fields, loaded.text)
        fields = normalize_fields(fields)
        data, validation = self.validator.validate(document_type, fields)
        confidence = compute_overall_confidence(fields, REQUIRED_FIELDS[document_type])
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)

        result = ExtractedDocument(
            trace_id=trace_id,
            filename=filename,
            document_type=document_type,
            summary=llm_response.summary,
            language=llm_response.language,
            data=data,
            fields=fields,
            field_confidence=field_confidence_map(fields),
            overall_confidence=confidence,
            validation=validation,
            warnings=warnings,
            metadata=DocumentMetadata(
                filename=filename,
                file_type=loaded.file_type,
                mime_type=mime_type,
                page_count=loaded.page_count,
                character_count=len(loaded.text),
                chunk_count=len(chunks),
                ocr_used=loaded.ocr_used,
                processing_ms=elapsed_ms,
            ),
            model=self.provider.model_name,
        )

        logger.info(
            "Document extraction completed",
            extra={"trace_id": trace_id, "document_filename": filename, "document_type": document_type},
        )
        return result

    def extract_batch(
        self,
        documents: list[InputDocument],
        requested_type: RequestedDocumentType = "auto",
    ) -> BatchExtractionResponse:
        batch_trace_id = str(uuid.uuid4())
        results: list[ExtractedDocument] = []
        failures: list[ExtractionFailure] = []

        logger.info("Starting batch extraction", extra={"trace_id": batch_trace_id})
        for document in documents:
            try:
                results.append(
                    self.extract_file(
                        document.content,
                        document.filename,
                        document.mime_type,
                        requested_type=requested_type,
                    )
                )
            except Exception as exc:
                logger.exception(
                    "Document extraction failed",
                    extra={"trace_id": batch_trace_id, "document_filename": document.filename},
                )
                failures.append(ExtractionFailure(filename=document.filename, error=str(exc)))

        overall = 0.0
        if results:
            overall = round(sum(result.overall_confidence for result in results) / len(results), 3)

        return BatchExtractionResponse(
            trace_id=batch_trace_id,
            documents=results,
            failed_documents=failures,
            overall_confidence=overall,
        )

    def _extract_with_retry(
        self,
        requested_type: RequestedDocumentType,
        chunks: list,
        trace_id: str,
        filename: str,
        warnings: list[str],
    ) -> dict:
        provider = self.provider
        attempts = self.settings.max_retries + 1

        for attempt in range(1, attempts + 1):
            try:
                logger.info(
                    "Calling extraction provider",
                    extra={
                        "trace_id": trace_id,
                        "document_filename": filename,
                        "attempt": attempt,
                        "provider": provider.name,
                    },
                )
                return provider.extract(requested_type, chunks, trace_id)
            except Exception as exc:
                warnings.append(f"LLM attempt {attempt} failed: {exc}")
                logger.warning(
                    "Extraction provider attempt failed",
                    extra={
                        "trace_id": trace_id,
                        "document_filename": filename,
                        "attempt": attempt,
                        "provider": provider.name,
                    },
                    exc_info=True,
                )

        if not isinstance(provider, RuleBasedProvider):
            warnings.append("Falling back to local rule-based extraction.")
            fallback = RuleBasedProvider()
            return fallback.extract(requested_type, chunks, trace_id)

        raise LLMProviderError("All extraction attempts failed.")
