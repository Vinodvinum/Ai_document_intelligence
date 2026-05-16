from __future__ import annotations

import json
from io import BytesIO
from typing import Any

import pandas as pd

from app.schemas import ExtractedDocument


def documents_to_rows(documents: list[ExtractedDocument]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for document in documents:
        row: dict[str, Any] = {
            "trace_id": document.trace_id,
            "filename": document.filename,
            "document_type": document.document_type,
            "overall_confidence": document.overall_confidence,
            "valid": document.validation.valid,
            "missing_required_fields": ", ".join(document.validation.missing_required_fields),
            "ocr_used": document.metadata.ocr_used,
            "page_count": document.metadata.page_count,
            "chunk_count": document.metadata.chunk_count,
            "processing_ms": document.metadata.processing_ms,
        }
        for key, value in document.data.items():
            row[key] = _cell_value(value)
            if key in document.field_confidence:
                row[f"{key}__confidence"] = document.field_confidence[key]
        rows.append(row)
    return rows


def documents_to_excel_bytes(documents: list[ExtractedDocument]) -> bytes:
    output = BytesIO()
    rows = documents_to_rows(documents)
    validation_rows = [
        {
            "trace_id": document.trace_id,
            "filename": document.filename,
            "schema": document.validation.schema_name,
            "valid": document.validation.valid,
            "missing_required_fields": ", ".join(document.validation.missing_required_fields),
            "errors": json.dumps(document.validation.errors, ensure_ascii=False),
            "warnings": " | ".join(document.warnings),
        }
        for document in documents
    ]

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame(rows).to_excel(writer, sheet_name="extractions", index=False)
        pd.DataFrame(validation_rows).to_excel(writer, sheet_name="validation", index=False)
    return output.getvalue()


def _cell_value(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return value
