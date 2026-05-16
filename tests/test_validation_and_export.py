from pathlib import Path

import pytest

from app.schemas import FieldExtraction
from app.services.excel_export import documents_to_excel_bytes
from app.services.extractor import DocumentExtractor
from app.services.llm import RuleBasedProvider, create_llm_provider
from app.services.validation import SchemaValidator
from app.core.config import Settings


def test_validator_reports_missing_invoice_required_fields() -> None:
    data, report = SchemaValidator().validate(
        "invoice",
        {"invoice_number": FieldExtraction(value="INV-9", confidence=0.8)},
    )

    assert data["invoice_number"] == "INV-9"
    assert not report.valid
    assert "total_amount" in report.missing_required_fields


@pytest.mark.parametrize("filename", ["invoice.txt"])
def test_excel_export_returns_xlsx_bytes(filename: str) -> None:
    extractor = DocumentExtractor(Settings(llm_provider="mock"), provider=RuleBasedProvider())
    document = extractor.extract_file(
        b"Acme LLC\nInvoice Number: INV-1\nDate: 2026-04-01\nTotal: 99.50",
        filename,
        "text/plain",
        requested_type="auto",
    )

    data = documents_to_excel_bytes([document])

    assert data.startswith(b"PK")


def test_pdf_sample_extracts_without_missing_dependency_warnings() -> None:
    extractor = DocumentExtractor(Settings(llm_provider="mock"), provider=RuleBasedProvider())
    document = extractor.extract_file(
        Path("examples/invoice_pdf_sample.pdf").read_bytes(),
        "invoice_pdf_sample.pdf",
        "application/pdf",
        requested_type="auto",
    )

    assert document.document_type == "invoice"
    assert document.validation.valid
    assert document.data["invoice_number"] == "INV-PDF-2026-018"
    assert not any("No module named" in warning for warning in document.warnings)


def test_deepseek_provider_can_be_selected_from_settings() -> None:
    provider = create_llm_provider(
        Settings(
            llm_provider="deepseek",
            deepseek_api_key="test-key",
            deepseek_model="deepseek-chat",
        )
    )

    assert provider.name == "deepseek"
    assert provider.model_name == "deepseek-chat"
