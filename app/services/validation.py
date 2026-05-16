from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from app.schemas import DOCUMENT_SCHEMAS, REQUIRED_FIELDS, FieldExtraction, ResolvedDocumentType, ValidationReport
from app.services.confidence import is_missing


class SchemaValidator:
    def validate(
        self,
        document_type: ResolvedDocumentType,
        fields: dict[str, FieldExtraction],
    ) -> tuple[dict[str, Any], ValidationReport]:
        raw_data = {key: field.value for key, field in fields.items()}
        schema_model = DOCUMENT_SCHEMAS[document_type]
        missing_required = [
            field_name
            for field_name in sorted(REQUIRED_FIELDS[document_type])
            if field_name not in raw_data or is_missing(raw_data[field_name])
        ]

        try:
            if document_type == "generic":
                model = schema_model.model_validate(self._shape_generic(raw_data))
            else:
                model = schema_model.model_validate(raw_data)
            data = model.model_dump(mode="json", exclude_none=False)
            report = ValidationReport(
                valid=not missing_required,
                schema_name=schema_model.__name__,
                missing_required_fields=missing_required,
                errors=[],
            )
            return data, report
        except ValidationError as exc:
            report = ValidationReport(
                valid=False,
                schema_name=schema_model.__name__,
                missing_required_fields=missing_required,
                errors=exc.errors(include_url=False),
            )
            return raw_data, report

    @staticmethod
    def _shape_generic(raw_data: dict[str, Any]) -> dict[str, Any]:
        if any(key in raw_data for key in ("key_values", "entities", "summary", "title", "dates", "amounts")):
            return raw_data
        return {"key_values": raw_data}
