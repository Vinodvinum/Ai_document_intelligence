from app.schemas import FieldExtraction
from app.services.chunker import TextChunk
from app.services.llm import RuleBasedProvider
from app.services.rule_engine import RuleEngine


def test_rule_based_invoice_extraction() -> None:
    text = """
    Acme Services LLC
    Invoice Number: INV-1001
    Date: 2026-04-01
    Subtotal: 100.00
    Tax: 18.00
    Total: 118.00
    """
    provider = RuleBasedProvider()

    result = provider.extract("auto", [TextChunk(index=0, text=text)])

    assert result["document_type"] == "invoice"
    assert result["fields"]["invoice_number"]["value"] == "INV-1001"
    assert result["fields"]["total_amount"]["value"] == 118.0


def test_rule_engine_computes_missing_total() -> None:
    fields = {
        "subtotal": FieldExtraction(value=200.0, confidence=0.7),
        "tax": FieldExtraction(value=36.0, confidence=0.7),
    }

    enriched = RuleEngine().apply("invoice", fields, "Invoice Number: INV-2")

    assert enriched["total_amount"].value == 236.0
    assert enriched["total_amount"].confidence > 0


def test_resume_core_skills_section_is_extracted() -> None:
    text = """
    VINOD M
    Data Analytics Developer
    sanatanivinodmnayak@gmail.com · +91 63613 19844 · Mysuru / Bengaluru (Hybrid) Portfolio: example.com

    PROFESSIONAL SUMMARY
    Data Analytics Developer with 1+ year of experience.

    CORE SKILLS
    ETL & Pipelines Extract · Transform · Load | Python ETL | Data Cleaning & Validation
    SQL Joins · Window Functions · Aggregations
    Python Pandas · NumPy · Streamlit · Google Sheets API
    BI & Dashboarding Power BI · KPI Design · Business Reporting

    WORK EXPERIENCE
    Data Analyst Jan 2025 - Jan 2026
    VisionVerse Technology · Mysuru
    (cid:127) Built Python-based ETL pipelines.

    EDUCATION
    MCA - Computer Science 2022 - 2024
    The National Institute of Engineering, Mysuru
    """

    result = RuleBasedProvider().extract("auto", [TextChunk(index=0, text=text)])

    assert result["document_type"] == "resume"
    assert result["fields"]["location"]["value"] == "Mysuru / Bengaluru (Hybrid)"
    assert "Python" in result["fields"]["skills"]["value"]
    assert "Power BI" in result["fields"]["skills"]["value"]
    assert result["fields"]["work_experience"]["value"][0]["company"] == "VisionVerse Technology"


def test_generic_note_that_mentions_resume_stays_generic() -> None:
    text = """
    Meeting Notes
    Summary: The team decided to improve resume extraction later, but this note is not a resume.
    Owner: Product Analytics
    """

    result = RuleBasedProvider().extract("auto", [TextChunk(index=0, text=text)])

    assert result["document_type"] == "generic"
