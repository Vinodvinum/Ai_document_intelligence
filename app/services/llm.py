from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.core.config import Settings
from app.schemas import FieldExtraction, RequestedDocumentType, ResolvedDocumentType
from app.services.chunker import TextChunk
from app.services.rule_engine import RuleEngine
from app.utils.json_utils import extract_json_object

logger = logging.getLogger(__name__)


class LLMProviderError(RuntimeError):
    pass


class BaseLLMProvider(ABC):
    name: str
    model_name: str

    @abstractmethod
    def extract(
        self,
        requested_type: RequestedDocumentType,
        chunks: list[TextChunk],
        trace_id: str,
    ) -> dict[str, Any]:
        raise NotImplementedError


class OpenAIProvider(BaseLLMProvider):
    name = "openai"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model_name = settings.openai_model
        if not settings.openai_api_key:
            raise LLMProviderError("OPENAI_API_KEY is not configured.")

    def extract(
        self,
        requested_type: RequestedDocumentType,
        chunks: list[TextChunk],
        trace_id: str,
    ) -> dict[str, Any]:
        try:
            from openai import OpenAI
        except Exception as exc:
            raise LLMProviderError(f"OpenAI SDK is not installed: {exc}") from exc

        client = OpenAI(api_key=self.settings.openai_api_key)
        messages = build_extraction_messages(requested_type, chunks, self.settings.max_llm_chars)
        response = client.chat.completions.create(
            model=self.settings.openai_model,
            messages=messages,
            temperature=self.settings.extraction_temperature,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        logger.info(
            "OpenAI extraction completed",
            extra={"trace_id": trace_id, "provider": self.name},
        )
        return extract_json_object(content)


class DeepSeekProvider(BaseLLMProvider):
    name = "deepseek"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model_name = settings.deepseek_model
        if not settings.deepseek_api_key:
            raise LLMProviderError("DEEPSEEK_API_KEY is not configured.")

    def extract(
        self,
        requested_type: RequestedDocumentType,
        chunks: list[TextChunk],
        trace_id: str,
    ) -> dict[str, Any]:
        messages = build_extraction_messages(requested_type, chunks, self.settings.max_llm_chars)
        payload = {
            "model": self.settings.deepseek_model,
            "messages": messages,
            "temperature": self.settings.extraction_temperature,
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self.settings.deepseek_api_key}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=120) as client:
                response = client.post(
                    f"{self.settings.deepseek_base_url.rstrip('/')}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                logger.info(
                    "DeepSeek extraction completed",
                    extra={"trace_id": trace_id, "provider": self.name},
                )
                return extract_json_object(content)
        except Exception as exc:
            raise LLMProviderError(f"DeepSeek extraction failed: {exc}") from exc


class OllamaProvider(BaseLLMProvider):
    name = "ollama"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model_name = settings.ollama_model

    def extract(
        self,
        requested_type: RequestedDocumentType,
        chunks: list[TextChunk],
        trace_id: str,
    ) -> dict[str, Any]:
        messages = build_extraction_messages(requested_type, chunks, self.settings.max_llm_chars)
        payload = {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {"temperature": self.settings.extraction_temperature},
        }
        try:
            with httpx.Client(timeout=120) as client:
                response = client.post(f"{self.settings.ollama_base_url.rstrip('/')}/api/chat", json=payload)
                response.raise_for_status()
                content = response.json()["message"]["content"]
                logger.info(
                    "Ollama extraction completed",
                    extra={"trace_id": trace_id, "provider": self.name},
                )
                return extract_json_object(content)
        except Exception as exc:
            raise LLMProviderError(f"Ollama extraction failed: {exc}") from exc


class RuleBasedProvider(BaseLLMProvider):
    name = "mock"
    model_name = "rule-based-fallback"

    def __init__(self) -> None:
        self.rules = RuleEngine()

    def extract(
        self,
        requested_type: RequestedDocumentType,
        chunks: list[TextChunk],
        trace_id: str | None = None,
    ) -> dict[str, Any]:
        text = "\n\n".join(chunk.text for chunk in chunks)
        document_type = self.rules.detect_document_type(text, requested_type)
        fields = self._extract_fields(document_type, text)
        return {
            "document_type": document_type,
            "summary": self._summary(text),
            "language": "unknown",
            "fields": {key: value.model_dump(mode="json") for key, value in fields.items()},
        }

    def _extract_fields(
        self,
        document_type: ResolvedDocumentType,
        text: str,
    ) -> dict[str, FieldExtraction]:
        fields: dict[str, FieldExtraction] = {}
        fields = self.rules.apply(document_type, fields, text)
        if document_type == "generic":
            self._extract_generic_pairs(fields, text)
        return fields

    @staticmethod
    def _summary(text: str) -> str:
        compact = " ".join(text.split())
        return compact[:500]

    @staticmethod
    def _extract_generic_pairs(fields: dict[str, FieldExtraction], text: str) -> None:
        for line in text.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            cleaned_key = re.sub(r"[^a-zA-Z0-9_ ]+", "", key).strip().lower().replace(" ", "_")
            cleaned_value = value.strip()
            if cleaned_key and cleaned_value and cleaned_key not in fields:
                fields[cleaned_key] = FieldExtraction(
                    value=cleaned_value,
                    confidence=0.4,
                    source_text=line.strip()[:500],
                    reason="fallback key-value line",
                )


def create_llm_provider(settings: Settings) -> BaseLLMProvider:
    if settings.llm_provider == "openai":
        return OpenAIProvider(settings)
    if settings.llm_provider == "deepseek":
        return DeepSeekProvider(settings)
    if settings.llm_provider == "ollama":
        return OllamaProvider(settings)
    if settings.llm_provider == "mock":
        return RuleBasedProvider()
    if settings.deepseek_api_key:
        return DeepSeekProvider(settings)
    if settings.openai_api_key:
        return OpenAIProvider(settings)
    if settings.ollama_enabled:
        return OllamaProvider(settings)
    return RuleBasedProvider()


def build_extraction_messages(
    requested_type: RequestedDocumentType,
    chunks: list[TextChunk],
    max_chars: int,
) -> list[dict[str, str]]:
    context_parts: list[str] = []
    used_chars = 0
    for chunk in chunks:
        remaining = max_chars - used_chars
        if remaining <= 0:
            break
        piece = f"[chunk {chunk.index}]\n{chunk.text}"
        context_parts.append(piece[:remaining])
        used_chars += len(piece[:remaining])

    system = (
        "You are a production document extraction engine. Return only valid JSON. "
        "Extract normalized fields from the document, preserve evidence snippets, "
        "and assign calibrated confidence scores from 0.0 to 1.0."
    )
    user = f"""
Requested document type: {requested_type}

Return a JSON object with this exact shape:
{{
  "document_type": "invoice|resume|report|generic",
  "summary": "brief neutral summary",
  "language": "detected language or unknown",
  "fields": {{
    "field_name": {{
      "value": "string, number, array, object, or null",
      "confidence": 0.0,
      "source_text": "short evidence snippet from the document",
      "page": null,
      "reason": "why this value was selected"
    }}
  }}
}}

Use these canonical field names when applicable.
Invoice: invoice_number, invoice_date, due_date, vendor_name, vendor_tax_id,
customer_name, currency, subtotal, tax, total_amount, payment_terms, line_items.
Resume: full_name, email, phone, location, skills, work_experience, education,
certifications, years_experience.
Report: title, report_date, author, organization, executive_summary,
key_findings, recommendations, metrics.
Generic: title, summary, entities, key_values, dates, amounts.

Rules:
- If a value is missing, use null with confidence 0.
- Do not invent values.
- Use arrays for repeated values.
- Use numbers for amounts where possible.
- Return JSON only.

Document text:
{chr(10).join(context_parts)}
""".strip()
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
