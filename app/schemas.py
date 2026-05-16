from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


RequestedDocumentType = Literal["auto", "invoice", "resume", "report", "generic"]
ResolvedDocumentType = Literal["invoice", "resume", "report", "generic"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FieldExtraction(BaseModel):
    value: Any = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source_text: str | None = None
    page: int | None = Field(default=None, ge=1)
    reason: str | None = None


class LineItem(BaseModel):
    description: str | None = None
    quantity: float | None = Field(default=None, ge=0)
    unit_price: float | None = None
    amount: float | None = None


class InvoiceData(BaseModel):
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    vendor_name: str | None = None
    vendor_tax_id: str | None = None
    customer_name: str | None = None
    currency: str | None = None
    subtotal: float | None = None
    tax: float | None = None
    total_amount: float | None = None
    payment_terms: str | None = None
    line_items: list[LineItem] = Field(default_factory=list)


class WorkExperience(BaseModel):
    company: str | None = None
    title: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    highlights: list[str] = Field(default_factory=list)


class Education(BaseModel):
    institution: str | None = None
    degree: str | None = None
    graduation_year: str | None = None


class ResumeData(BaseModel):
    full_name: str | None = None
    email: EmailStr | str | None = None
    phone: str | None = None
    location: str | None = None
    skills: list[str] = Field(default_factory=list)
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    years_experience: float | None = Field(default=None, ge=0)


class ReportData(BaseModel):
    title: str | None = None
    report_date: str | None = None
    author: str | None = None
    organization: str | None = None
    executive_summary: str | None = None
    key_findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)


class GenericData(BaseModel):
    title: str | None = None
    summary: str | None = None
    entities: dict[str, Any] = Field(default_factory=dict)
    key_values: dict[str, Any] = Field(default_factory=dict)
    dates: list[str] = Field(default_factory=list)
    amounts: list[float] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class ValidationReport(BaseModel):
    valid: bool = True
    schema_name: str
    missing_required_fields: list[str] = Field(default_factory=list)
    errors: list[dict[str, Any]] = Field(default_factory=list)


class DocumentMetadata(BaseModel):
    filename: str
    file_type: str
    mime_type: str | None = None
    page_count: int | None = None
    character_count: int = 0
    chunk_count: int = 0
    ocr_used: bool = False
    processing_ms: int = 0


class ExtractedDocument(BaseModel):
    trace_id: str
    filename: str
    document_type: ResolvedDocumentType
    summary: str | None = None
    language: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    fields: dict[str, FieldExtraction] = Field(default_factory=dict)
    field_confidence: dict[str, float] = Field(default_factory=dict)
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    validation: ValidationReport
    warnings: list[str] = Field(default_factory=list)
    metadata: DocumentMetadata
    model: str
    created_at: datetime = Field(default_factory=utc_now)


class ExtractionFailure(BaseModel):
    filename: str
    error: str
    trace_id: str | None = None


class BatchExtractionResponse(BaseModel):
    trace_id: str
    documents: list[ExtractedDocument] = Field(default_factory=list)
    failed_documents: list[ExtractionFailure] = Field(default_factory=list)
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=utc_now)


class ExtractionLLMResponse(BaseModel):
    document_type: ResolvedDocumentType = "generic"
    summary: str | None = None
    language: str | None = None
    fields: dict[str, FieldExtraction] = Field(default_factory=dict)


DOCUMENT_SCHEMAS: dict[ResolvedDocumentType, type[BaseModel]] = {
    "invoice": InvoiceData,
    "resume": ResumeData,
    "report": ReportData,
    "generic": GenericData,
}

REQUIRED_FIELDS: dict[ResolvedDocumentType, set[str]] = {
    "invoice": {"invoice_number", "vendor_name", "invoice_date", "total_amount"},
    "resume": {"full_name", "email", "skills"},
    "report": {"title", "executive_summary", "key_findings"},
    "generic": {"summary"},
}
