from __future__ import annotations

import csv
import json
import re
from io import StringIO
from typing import Any

from app.schemas import FieldExtraction, ResolvedDocumentType
from app.services.confidence import is_missing


class RuleEngine:
    """Fallback and enrichment rules that keep extraction useful when model output is sparse."""

    DATE_PATTERN = re.compile(
        r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}|"
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b",
        re.IGNORECASE,
    )
    MONEY_PATTERN = re.compile(r"(?:USD|INR|EUR|GBP|\$|Rs\.?|₹)?\s*([0-9][0-9,]*(?:\.\d{1,2})?)")
    EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
    PHONE_PATTERN = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
    MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*"
    KNOWN_SKILLS = (
        "Python",
        "SQL",
        "Pandas",
        "NumPy",
        "Power BI",
        "Streamlit",
        "ETL",
        "OLAP",
        "KPI Tracking",
        "Data Pipelines",
        "Data Validation",
        "Data Cleaning",
        "Business Intelligence",
        "Dashboarding",
        "NLP",
        "Machine Learning",
        "Data Warehousing",
        "Linux",
        "Root Cause Analysis",
        "Business Reporting",
        "Data Transformation",
        "Informatica",
        "Talend",
        "Matplotlib",
        "Plotly",
        "Google Sheets API",
        "OpenAI API",
        "TensorFlow",
        "PyTorch",
        "YOLOv5",
        "Transformers",
        "NER",
        "Text Classification",
        "Computer Vision",
        "Git",
        "Jupyter",
        "VS Code",
        "Shell Scripting",
        "FastAPI",
        "LangChain",
        "Pydantic",
        "OCR",
    )

    def apply(
        self,
        document_type: ResolvedDocumentType,
        fields: dict[str, FieldExtraction],
        text: str,
    ) -> dict[str, FieldExtraction]:
        enriched = dict(fields)
        if document_type == "invoice":
            self._invoice_rules(enriched, text)
        elif document_type == "resume":
            self._resume_rules(enriched, text)
        elif document_type == "report":
            self._report_rules(enriched, text)
        else:
            self._generic_rules(enriched, text)
        return enriched

    @staticmethod
    def detect_document_type(text: str, requested_type: str, model_type: str | None = None) -> ResolvedDocumentType:
        if requested_type in {"invoice", "resume", "report", "generic"}:
            return requested_type  # type: ignore[return-value]
        if model_type in {"invoice", "resume", "report", "generic"} and model_type != "generic":
            return model_type  # type: ignore[return-value]

        scores = {
            "invoice": _score_patterns(
                text,
                (
                    (r"\binvoice[\s_-]*(?:number|no\.?|#)\b", 4),
                    (r"\bbill[\s_-]+to\b", 3),
                    (r"\bamount[\s_-]+due\b|\bbalance[\s_-]+due\b", 3),
                    (r"\bsubtotal\b", 2),
                    (r"\btotal\b\s*[:#-]", 2),
                    (r"\btotal[\s_-]*amount\b", 2),
                    (r"\btax\b\s*[:#-]", 1),
                ),
            ),
            "resume": _score_patterns(
                text,
                (
                    (r"\bskills?\b[\"']?\s*[:#-]", 4),
                    (r"\bcore\s+skills\b|\btechnical\s+skills\b", 4),
                    (r"\bwork\s+experience\b", 3),
                    (r"\bprofessional\s+summary\b", 2),
                    (r"\beducation\b", 2),
                    (r"\bcurriculum\s+vitae\b", 3),
                    (r"\bresume\b", 2),
                    (r"\bfull[\s_-]*name\b", 2),
                    (r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", 1),
                ),
            ),
            "report": _score_patterns(
                text,
                (
                    (r"\bexecutive[\s_-]+summary\b", 4),
                    (r"\bkey[\s_-]+findings\b|\bfindings\b", 3),
                    (r"\brecommendations\b", 3),
                    (r"\bauthor\b\s*[:#-]", 1),
                    (r"\breport\b", 2),
                ),
            ),
        }
        best_type = max(scores, key=scores.get)
        return best_type if scores[best_type] >= 3 else "generic"  # type: ignore[return-value]

    def _invoice_rules(self, fields: dict[str, FieldExtraction], text: str) -> None:
        self._set_if_missing(
            fields,
            "invoice_number",
            self._find_after_label(text, r"invoice[\s_-]*(?:number|no\.?|#)"),
            0.62,
            "fallback regex: invoice number",
        )
        self._set_if_missing(
            fields,
            "invoice_date",
            self._find_labeled_date(text, r"(?:invoice[\s_-]*)?date"),
            0.58,
            "fallback regex: invoice date",
        )
        self._set_if_missing(
            fields,
            "due_date",
            self._find_labeled_date(text, r"due[\s_-]*date"),
            0.58,
            "fallback regex: due date",
        )
        self._set_if_missing(
            fields,
            "total_amount",
            self._find_labeled_money(text, r"(?:total(?:[\s_-]*amount)?|amount[\s_-]*due|balance[\s_-]*due|grand[\s_-]*total)"),
            0.63,
            "fallback regex: total amount",
        )
        self._set_if_missing(
            fields,
            "subtotal",
            self._find_labeled_money(text, r"subtotal"),
            0.55,
            "fallback regex: subtotal",
        )
        self._set_if_missing(
            fields,
            "tax",
            self._find_labeled_money(text, r"(?:tax|gst|vat)"),
            0.55,
            "fallback regex: tax",
        )
        self._set_if_missing(fields, "currency", self._find_currency(text), 0.5, "fallback currency detection")

        if self._missing(fields, "total_amount"):
            subtotal = self._as_float(self._value(fields, "subtotal"))
            tax = self._as_float(self._value(fields, "tax"))
            if subtotal is not None and tax is not None:
                self._set_if_missing(
                    fields,
                    "total_amount",
                    round(subtotal + tax, 2),
                    0.52,
                    "computed subtotal plus tax",
                )

        vendor = self._first_business_line(text)
        self._set_if_missing(fields, "vendor_name", vendor, 0.45, "fallback first business-like line")

    def _resume_rules(self, fields: dict[str, FieldExtraction], text: str) -> None:
        structured = self._structured_values(text)

        self._set_if_missing(
            fields,
            "full_name",
            self._structured_first(structured, "full_name", "name"),
            0.68,
            "fallback structured full name",
        )
        self._set_if_missing(
            fields,
            "location",
            self._structured_first(structured, "location", "city"),
            0.62,
            "fallback structured location",
        )

        email = self._search(self.EMAIL_PATTERN, text) or self._structured_first(structured, "email", "email_address")
        self._set_if_missing(fields, "email", email, 0.72, "fallback regex: email")

        phone = self._search(self.PHONE_PATTERN, text) or self._structured_first(structured, "phone", "mobile")
        self._set_if_missing(fields, "phone", phone, 0.58, "fallback regex: phone")

        name = self._first_person_line(text)
        self._set_if_missing(fields, "full_name", name, 0.48, "fallback first person-like line")

        location = self._extract_location(text)
        self._set_if_missing(fields, "location", location, 0.5, "fallback contact line location")

        skills = self._extract_skills(text, structured)
        self._set_if_missing(fields, "skills", skills, 0.66, "fallback resume skills section")

        work_experience = self._extract_work_experience(text)
        self._set_if_missing(fields, "work_experience", work_experience, 0.55, "fallback work experience section")

        education = self._extract_education(text)
        self._set_if_missing(fields, "education", education, 0.52, "fallback education section")

        years = self._extract_years_experience(text) or self._as_float(
            self._structured_first(structured, "years_experience", "experience_years")
        )
        self._set_if_missing(fields, "years_experience", years, 0.46, "fallback years experience")

    def _report_rules(self, fields: dict[str, FieldExtraction], text: str) -> None:
        structured = self._structured_values(text)
        self._set_if_missing(fields, "title", self._structured_first(structured, "title", "report_title"), 0.68, "fallback structured report title")
        self._set_if_missing(fields, "report_date", self._structured_first(structured, "report_date", "date"), 0.62, "fallback structured report date")
        self._set_if_missing(fields, "author", self._structured_first(structured, "author"), 0.6, "fallback structured author")
        self._set_if_missing(fields, "organization", self._structured_first(structured, "organization"), 0.6, "fallback structured organization")
        self._set_if_missing(fields, "executive_summary", self._structured_first(structured, "executive_summary", "summary"), 0.66, "fallback structured summary")
        self._set_if_missing(fields, "key_findings", self._structured_list(structured, "key_findings", "findings"), 0.62, "fallback structured findings")
        self._set_if_missing(fields, "recommendations", self._structured_list(structured, "recommendations"), 0.62, "fallback structured recommendations")

        title = self._first_nonempty_line(text)
        self._set_if_missing(fields, "title", title, 0.52, "fallback first line as title")

        date_match = self.DATE_PATTERN.search(text)
        self._set_if_missing(
            fields,
            "report_date",
            date_match.group(0) if date_match else None,
            0.5,
            "fallback first date",
        )

        summary = self._extract_section(text, "executive summary", ("findings", "key findings", "recommendations"))
        self._set_if_missing(fields, "executive_summary", summary, 0.55, "fallback executive summary section")

        findings = self._extract_bullets_after(text, ("key findings", "findings"))
        self._set_if_missing(fields, "key_findings", findings, 0.5, "fallback findings bullets")

    def _generic_rules(self, fields: dict[str, FieldExtraction], text: str) -> None:
        structured = self._structured_values(text)
        self._set_if_missing(fields, "title", self._first_nonempty_line(text), 0.45, "fallback first line")
        summary = self._structured_first(structured, "summary", "description", "notes")
        summary = summary or (" ".join(text.split())[:800] if text.strip() else None)
        self._set_if_missing(fields, "summary", summary, 0.35, "fallback text preview")
        if structured:
            self._set_if_missing(fields, "key_values", structured, 0.48, "fallback structured key-value data")
        dates = self.DATE_PATTERN.findall(text)
        self._set_if_missing(fields, "dates", dates[:20], 0.42, "fallback date detection")

    def _set_if_missing(
        self,
        fields: dict[str, FieldExtraction],
        key: str,
        value: Any,
        confidence: float,
        reason: str,
    ) -> None:
        if is_missing(value) or not self._missing(fields, key):
            return
        fields[key] = FieldExtraction(
            value=value,
            confidence=confidence,
            source_text=str(value)[:500] if value is not None else None,
            reason=reason,
        )

    @staticmethod
    def _missing(fields: dict[str, FieldExtraction], key: str) -> bool:
        return key not in fields or is_missing(fields[key].value)

    @staticmethod
    def _value(fields: dict[str, FieldExtraction], key: str) -> Any:
        return fields[key].value if key in fields else None

    @staticmethod
    def _search(pattern: re.Pattern[str], text: str) -> str | None:
        match = pattern.search(text)
        return match.group(0).strip() if match else None

    def _find_after_label(self, text: str, label_pattern: str) -> str | None:
        pattern = re.compile(
            self._label(label_pattern) + r"[\"']?\s*[:#,\-=]?\s*[\"']?([A-Z0-9][A-Z0-9/-]{2,})",
            re.IGNORECASE,
        )
        match = pattern.search(text)
        return match.group(1).strip() if match else None

    def _find_labeled_date(self, text: str, label_pattern: str) -> str | None:
        pattern = re.compile(
            self._label(label_pattern) + r"[\"']?\s*[:#,\-=]?\s*[\"']?(" + self.DATE_PATTERN.pattern + r")",
            re.IGNORECASE,
        )
        match = pattern.search(text)
        return match.group(1).strip() if match else None

    def _find_labeled_money(self, text: str, label_pattern: str) -> float | None:
        pattern = re.compile(
            self._label(label_pattern)
            + r"[\"']?\s*[:#,\-=]?\s*[\"']?(?:USD|INR|EUR|GBP|\$|Rs\.?|₹)?\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
            re.IGNORECASE,
        )
        match = pattern.search(text)
        if not match:
            return None
        return self._as_float(match.group(1))

    @staticmethod
    def _label(label_pattern: str) -> str:
        return r"(?<![A-Za-z])(?:" + label_pattern + r")(?![A-Za-z])"

    @staticmethod
    def _as_float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(str(value).replace(",", "").strip())
        except ValueError:
            return None

    @staticmethod
    def _find_currency(text: str) -> str | None:
        lowered = text.lower()
        if "₹" in text or "inr" in lowered or "rs." in lowered:
            return "INR"
        if "$" in text or "usd" in lowered:
            return "USD"
        if "eur" in lowered or "€" in text:
            return "EUR"
        if "gbp" in lowered or "£" in text:
            return "GBP"
        return None

    @staticmethod
    def _first_nonempty_line(text: str) -> str | None:
        for line in text.splitlines():
            cleaned = line.strip(" -\t")
            if len(cleaned) >= 3:
                return cleaned[:180]
        return None

    def _first_business_line(self, text: str) -> str | None:
        for line in text.splitlines()[:12]:
            cleaned = line.strip()
            if not cleaned:
                continue
            lowered = cleaned.lower()
            if any(skip in lowered for skip in ("invoice", "bill to", "ship to", "date", "total")):
                continue
            if any(mark in lowered for mark in ("inc", "llc", "ltd", "limited", "solutions", "services", "company", "corp")):
                return cleaned[:180]
        return self._first_nonempty_line(text)

    @staticmethod
    def _first_person_line(text: str) -> str | None:
        for line in text.splitlines()[:8]:
            cleaned = line.strip()
            if not cleaned or "@" in cleaned:
                continue
            if len(cleaned.split()) in {2, 3, 4} and not any(char.isdigit() for char in cleaned):
                return cleaned[:120]
        return None

    def _extract_skills(self, text: str, structured: dict[str, Any] | None = None) -> list[str]:
        skills: list[str] = []
        structured = structured or {}
        skills.extend(str(skill) for skill in self._structured_list(structured, "skills", "core_skills", "technical_skills"))

        direct_match = re.search(r"[\"']?skills?[\"']?\s*[:=\-]\s*(.+)", text, flags=re.IGNORECASE)
        if direct_match:
            skills.extend(self._split_skill_text(direct_match.group(1).splitlines()[0]))

        section = self._extract_section_by_headings(
            text,
            ("core skills", "technical skills", "skills"),
            ("work experience", "professional experience", "experience", "projects", "education", "certifications"),
        )
        if section:
            skills.extend(self._split_skill_text(section))

        searchable = f"{section or ''}\n{text[-1800:]}"
        for skill in self.KNOWN_SKILLS:
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])", searchable, flags=re.IGNORECASE):
                skills.append(skill)

        return self._unique_clean_values(skills, limit=60)

    @staticmethod
    def _extract_years_experience(text: str) -> float | None:
        match = re.search(r"(\d+(?:\.\d+)?)\+?\s+years?\s+(?:of\s+)?experience", text, flags=re.IGNORECASE)
        return float(match.group(1)) if match else None

    def _extract_location(self, text: str) -> str | None:
        for line in text.splitlines()[:8]:
            if "@" not in line and not self.PHONE_PATTERN.search(line):
                continue
            parts = [part.strip() for part in re.split(r"\s*(?:\u00b7|\||,)\s*", line) if part.strip()]
            for part in parts:
                part = re.split(r"\b(?:portfolio|github|linkedin|http)\b", part, flags=re.IGNORECASE)[0].strip()
                lowered = part.lower()
                if "@" in part or self.PHONE_PATTERN.fullmatch(part):
                    continue
                if re.search(r"[A-Za-z]{3,}", part):
                    return part[:120]
        return None

    def _extract_work_experience(self, text: str) -> list[dict[str, Any]]:
        section = self._extract_section_by_headings(
            text,
            ("work experience", "professional experience", "experience"),
            ("projects", "education", "certifications", "core skills", "technical skills"),
        )
        if not section:
            return []

        lines = [line.strip() for line in section.splitlines() if line.strip()]
        experiences: list[dict[str, Any]] = []
        current: dict[str, Any] | None = None
        date_range = re.compile(
            rf"(.+?)\s+(({self.MONTH}\s+\d{{4}}|\d{{4}})\s*(?:-|\u2013|to)\s*({self.MONTH}\s+\d{{4}}|present|current|\d{{4}}))",
            flags=re.IGNORECASE,
        )

        index = 0
        while index < len(lines):
            line = self._clean_bullet(lines[index])
            match = date_range.search(line)
            if match:
                if current:
                    experiences.append(current)
                title, company = self._split_title_company(match.group(1).strip())
                current = {
                    "company": company,
                    "title": title,
                    "start_date": match.group(3),
                    "end_date": match.group(4),
                    "highlights": [],
                }
                if not current["company"] and index + 1 < len(lines):
                    next_line = self._clean_bullet(lines[index + 1])
                    if not date_range.search(next_line):
                        current["company"] = next_line.split("\u00b7")[0].strip()
                        index += 1
            elif current and self._looks_like_bullet(lines[index]):
                current["highlights"].append(line[:350])
            index += 1

        if current:
            experiences.append(current)
        return experiences[:8]

    def _extract_education(self, text: str) -> list[dict[str, Any]]:
        section = self._extract_section_by_headings(
            text,
            ("education",),
            ("certifications", "projects", "skills", "core skills", "work experience"),
        )
        if not section:
            return []

        lines = [line.strip() for line in section.splitlines() if line.strip()]
        education: list[dict[str, Any]] = []
        degree_pattern = re.compile(r"(.+?)\s+(\d{4})\s*(?:-|\u2013|to)\s*(\d{4}|present|current)", flags=re.IGNORECASE)
        index = 0
        while index < len(lines):
            line = self._clean_bullet(lines[index])
            match = degree_pattern.search(line)
            if match:
                institution = None
                if index + 1 < len(lines) and not degree_pattern.search(lines[index + 1]):
                    institution = self._clean_bullet(lines[index + 1]).split("CGPA")[0].strip()
                    index += 1
                education.append(
                    {
                        "institution": institution,
                        "degree": match.group(1).strip(" -"),
                        "graduation_year": match.group(3),
                    }
                )
            index += 1
        return education[:8]

    @staticmethod
    def _split_title_company(value: str) -> tuple[str | None, str | None]:
        parts = [part.strip() for part in value.split(",") if part.strip()]
        if len(parts) >= 2:
            return parts[0], parts[1]
        return value or None, None

    @staticmethod
    def _looks_like_bullet(line: str) -> bool:
        return bool(re.match(r"\s*(?:[-*\u2022]|\(cid:\d+\)|[a-z]\s)", line, flags=re.IGNORECASE))

    @staticmethod
    def _clean_bullet(line: str) -> str:
        return re.sub(r"^\s*(?:[-*\u2022]|\(cid:\d+\)|[a-z]\s)+\s*", "", line).strip()

    def _split_skill_text(self, text: str) -> list[str]:
        rough_parts = re.split(r"\s*(?:\u00b7|\||,|;|\n|/)\s*", text)
        cleaned: list[str] = []
        for part in rough_parts:
            value = part.strip(" .:-[]{}\"'")
            value = re.sub(
                r"^(?:etl\s*&\s*pipelines|sql|python|bi\s*&\s*dashboarding|olap\s*&\s*warehousing|ml\s*&\s*nlp|tools)\s+",
                "",
                value,
                flags=re.IGNORECASE,
            )
            if 2 <= len(value) <= 80 and not self.DATE_PATTERN.search(value) and "@" not in value:
                cleaned.append(value)
        return cleaned

    @staticmethod
    def _unique_clean_values(values: list[Any], limit: int = 40) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for value in values:
            if value is None:
                continue
            cleaned = str(value).strip(" .;:-[]{}\"'")
            if not cleaned or len(cleaned) > 90:
                continue
            key = cleaned.casefold()
            if key in seen:
                continue
            seen.add(key)
            result.append(cleaned)
            if len(result) >= limit:
                break
        return result

    @staticmethod
    def _extract_section(text: str, heading: str, stop_headings: tuple[str, ...]) -> str | None:
        pattern = re.compile(re.escape(heading) + r"\s*[:\n-]\s*(.+)", flags=re.IGNORECASE | re.DOTALL)
        match = pattern.search(text)
        if not match:
            return None
        section = match.group(1)
        stop_positions = [
            section.lower().find(stop)
            for stop in stop_headings
            if section.lower().find(stop) > 0
        ]
        if stop_positions:
            section = section[: min(stop_positions)]
        return " ".join(section.split())[:1200] or None

    @staticmethod
    def _extract_section_by_headings(
        text: str,
        headings: tuple[str, ...],
        stop_headings: tuple[str, ...],
    ) -> str | None:
        lines = text.splitlines()
        start_index: int | None = None
        for index, line in enumerate(lines):
            normalized = re.sub(r"[^a-z0-9]+", " ", line.lower()).strip()
            if any(normalized == heading or normalized.startswith(heading + " ") for heading in headings):
                start_index = index + 1
                break
        if start_index is None:
            return None

        collected: list[str] = []
        for line in lines[start_index:]:
            normalized = re.sub(r"[^a-z0-9]+", " ", line.lower()).strip()
            if any(normalized == heading or normalized.startswith(heading + " ") for heading in stop_headings):
                break
            collected.append(line)
        section = "\n".join(collected).strip()
        return section or None

    @staticmethod
    def _extract_bullets_after(text: str, headings: tuple[str, ...]) -> list[str]:
        lowered = text.lower()
        start = -1
        for heading in headings:
            start = lowered.find(heading)
            if start >= 0:
                break
        if start < 0:
            return []
        section = text[start:].splitlines()[1:12]
        bullets: list[str] = []
        for line in section:
            cleaned = line.strip(" -*\t")
            if cleaned:
                bullets.append(cleaned[:300])
        return bullets[:10]

    def _structured_values(self, text: str) -> dict[str, Any]:
        stripped = text.strip()
        if not stripped:
            return {}

        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return {self._normalize_key(key): value for key, value in parsed.items()}
        except json.JSONDecodeError:
            pass

        try:
            reader = csv.DictReader(StringIO(stripped))
            rows = list(reader)
            fieldnames = {field.lower() for field in reader.fieldnames or []}
            if rows and {"field", "value"}.issubset(fieldnames):
                result: dict[str, Any] = {}
                for row in rows:
                    lowered = {key.lower(): value for key, value in row.items() if key}
                    result[self._normalize_key(lowered.get("field", ""))] = lowered.get("value")
                return result
            if rows:
                return {self._normalize_key(key): value for key, value in rows[0].items() if key}
        except csv.Error:
            pass

        return {}

    @staticmethod
    def _normalize_key(key: Any) -> str:
        return re.sub(r"[^a-z0-9]+", "_", str(key).strip().lower()).strip("_")

    def _structured_first(self, values: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            normalized = self._normalize_key(key)
            if normalized in values and not is_missing(values[normalized]):
                return values[normalized]
        return None

    def _structured_list(self, values: dict[str, Any], *keys: str) -> list[Any]:
        value = self._structured_first(values, *keys)
        if is_missing(value):
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            return list(value)
        return [part.strip() for part in re.split(r"[,|;]", str(value)) if part.strip()]


def _score_patterns(text: str, weighted_patterns: tuple[tuple[str, int], ...]) -> int:
    return sum(weight for pattern, weight in weighted_patterns if re.search(pattern, text, flags=re.IGNORECASE))
