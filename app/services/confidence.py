from __future__ import annotations

from typing import Any

from app.schemas import FieldExtraction


def is_missing(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def normalize_fields(fields: dict[str, FieldExtraction]) -> dict[str, FieldExtraction]:
    normalized: dict[str, FieldExtraction] = {}
    for key, field in fields.items():
        if not key:
            continue
        confidence = max(0.0, min(1.0, float(field.confidence or 0.0)))
        normalized[key.strip()] = FieldExtraction(
            value=field.value,
            confidence=confidence,
            source_text=field.source_text,
            page=field.page,
            reason=field.reason,
        )
    return normalized


def field_confidence_map(fields: dict[str, FieldExtraction]) -> dict[str, float]:
    return {key: round(value.confidence, 3) for key, value in fields.items()}


def compute_overall_confidence(fields: dict[str, FieldExtraction], required_fields: set[str]) -> float:
    present_fields = [field for field in fields.values() if not is_missing(field.value)]
    if not present_fields:
        return 0.0

    average_confidence = sum(field.confidence for field in present_fields) / len(present_fields)
    if not required_fields:
        return round(max(0.0, min(1.0, average_confidence)), 3)

    present_required = sum(
        1 for name in required_fields if name in fields and not is_missing(fields[name].value)
    )
    required_coverage = present_required / len(required_fields)
    score = (average_confidence * 0.75) + (required_coverage * 0.25)
    return round(max(0.0, min(1.0, score)), 3)
