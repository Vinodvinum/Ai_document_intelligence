from __future__ import annotations

import json
import mimetypes
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.schemas import BatchExtractionResponse, ExtractedDocument
from app.services.excel_export import documents_to_excel_bytes, documents_to_rows
from app.services.extractor import DocumentExtractor, InputDocument

ROOT_DIR = Path(__file__).parent
SAMPLE_DIR = ROOT_DIR / "examples"
SUPPORTED_UPLOADS = ["pdf", "png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp", "txt", "md", "csv", "json"]
TEXT_PREVIEW_EXTENSIONS = {".txt", ".md", ".csv", ".json"}
DOCUMENT_TYPES = ["auto", "invoice", "resume", "report", "generic"]
SAMPLE_SETS = {
    "Invoice samples": [
        "invoice.txt",
        "invoice_pdf_sample.pdf",
        "invoice_image_sample.png",
        "invoice_fields.csv",
        "extraction_payload.json",
    ],
    "Resume samples": [
        "resume.txt",
        "resume.md",
        "resume_pdf_sample.pdf",
        "resume_image_sample.png",
        "resume_fields.csv",
        "resume_payload.json",
    ],
    "Report samples": [
        "report.txt",
        "report.md",
        "report_pdf_sample.pdf",
        "report_image_sample.png",
        "report_fields.csv",
        "report_payload.json",
    ],
    "Generic samples": [
        "generic.txt",
        "generic.md",
        "generic_pdf_sample.pdf",
        "generic_image_sample.png",
        "generic_fields.csv",
        "generic_payload.json",
    ],
    "Image formats": [
        "invoice_image_sample.png",
        "invoice_image_sample.jpg",
        "invoice_image_sample.jpeg",
        "invoice_image_sample.webp",
        "invoice_image_sample.bmp",
        "invoice_image_sample.tif",
        "invoice_image_sample.tiff",
    ],
    "All demo samples": [
        "invoice.txt",
        "invoice_pdf_sample.pdf",
        "invoice_image_sample.png",
        "invoice_fields.csv",
        "extraction_payload.json",
        "resume.txt",
        "resume.md",
        "resume_pdf_sample.pdf",
        "resume_image_sample.png",
        "resume_fields.csv",
        "resume_payload.json",
        "report.txt",
        "report.md",
        "report_pdf_sample.pdf",
        "report_image_sample.png",
        "report_fields.csv",
        "report_payload.json",
        "generic.txt",
        "generic.md",
        "generic_pdf_sample.pdf",
        "generic_image_sample.png",
        "generic_fields.csv",
        "generic_payload.json",
    ],
}


@st.cache_resource
def get_cached_extractor() -> DocumentExtractor:
    settings = get_settings()
    configure_logging(settings)
    return DocumentExtractor(settings)


def sample_documents(sample_set: str) -> list[InputDocument]:
    documents: list[InputDocument] = []
    for filename in SAMPLE_SETS[sample_set]:
        path = SAMPLE_DIR / filename
        documents.append(
            InputDocument(
                content=path.read_bytes(),
                filename=path.name,
                mime_type=guess_mime_type(path),
            )
        )
    return documents


def guess_mime_type(path: Path) -> str | None:
    mime_type, _ = mimetypes.guess_type(path.name)
    if path.suffix.lower() in {".md", ".csv", ".json"}:
        return "text/plain"
    return mime_type


def uploaded_documents(files: list[Any]) -> list[InputDocument]:
    return [
        InputDocument(
            content=file.getvalue(),
            filename=file.name,
            mime_type=file.type,
        )
        for file in files
    ]


def compact_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def preview_document(document: InputDocument) -> None:
    suffix = Path(document.filename).suffix.lower()
    if suffix in TEXT_PREVIEW_EXTENSIONS:
        language = {
            ".csv": "csv",
            ".json": "json",
            ".md": "markdown",
        }.get(suffix, "text")
        st.code(document.content.decode("utf-8", errors="replace"), language=language)
        return

    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}:
        st.image(document.content, caption=document.filename, use_column_width=True)
        return

    if suffix == ".pdf":
        st.caption(f"{document.filename} | {len(document.content):,} bytes")
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(document.content))
            preview = "\n\n".join((page.extract_text() or "") for page in reader.pages[:2]).strip()
            if preview:
                st.code(preview[:1800], language="text")
            else:
                st.info("PDF preview has no embedded text; extraction will try OCR if enabled.")
        except Exception as exc:
            st.info(f"PDF preview unavailable: {exc}")
        return

    st.caption(f"{document.filename} | {len(document.content):,} bytes")


def badge(text: str, tone: str) -> str:
    colors = {
        "green": ("#dcfce7", "#166534", "#86efac"),
        "amber": ("#fef3c7", "#92400e", "#fcd34d"),
        "blue": ("#dbeafe", "#1d4ed8", "#93c5fd"),
        "red": ("#fee2e2", "#991b1b", "#fca5a5"),
        "gray": ("#f1f5f9", "#334155", "#cbd5e1"),
    }
    background, color, border = colors[tone]
    return (
        f"<span class='badge' style='background:{background};color:{color};"
        f"border-color:{border};'>{text}</span>"
    )


def document_table(document: ExtractedDocument) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for field, value in document.data.items():
        rows.append(
            {
                "Field": field,
                "Value": compact_value(value),
                "Confidence": document.field_confidence.get(field, 0.0),
            }
        )
    return pd.DataFrame(rows)


def render_document(document: ExtractedDocument) -> None:
    valid_tone = "green" if document.validation.valid else "amber"
    confidence_tone = "green" if document.overall_confidence >= 0.7 else "amber"
    st.markdown(
        " ".join(
            [
                f"### {document.filename}",
                badge(document.document_type, "blue"),
                badge(f"confidence {document.overall_confidence:.2f}", confidence_tone),
                badge("valid" if document.validation.valid else "needs review", valid_tone),
            ]
        ),
        unsafe_allow_html=True,
    )

    metric_cols = st.columns(5)
    metric_cols[0].metric("Fields", len(document.data))
    metric_cols[1].metric("Chunks", document.metadata.chunk_count)
    metric_cols[2].metric("Characters", f"{document.metadata.character_count:,}")
    metric_cols[3].metric("OCR", "Yes" if document.metadata.ocr_used else "No")
    metric_cols[4].metric("Time", f"{document.metadata.processing_ms} ms")

    if document.warnings:
        st.warning(" | ".join(document.warnings))

    table = document_table(document)
    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Confidence": st.column_config.ProgressColumn(
                "Confidence",
                min_value=0,
                max_value=1,
                format="%.2f",
            )
        },
    )

    details = st.tabs(["JSON", "Validation", "Evidence", "Metadata"])
    with details[0]:
        st.json(document.data)
    with details[1]:
        st.json(document.validation.model_dump(mode="json"))
    with details[2]:
        st.json({key: field.model_dump(mode="json") for key, field in document.fields.items()})
    with details[3]:
        st.json(document.metadata.model_dump(mode="json"))


def render_results(batch: BatchExtractionResponse) -> None:
    st.session_state["last_batch"] = batch

    metric_cols = st.columns(4)
    metric_cols[0].metric("Documents", len(batch.documents))
    metric_cols[1].metric("Failures", len(batch.failed_documents))
    metric_cols[2].metric("Batch confidence", f"{batch.overall_confidence:.2f}")
    metric_cols[3].metric("Trace", batch.trace_id[:8])

    if batch.failed_documents:
        st.error("Some files failed.")
        st.json([failure.model_dump() for failure in batch.failed_documents])

    if not batch.documents:
        return

    summary_rows = documents_to_rows(batch.documents)
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

    json_bytes = json.dumps(batch.model_dump(mode="json"), ensure_ascii=False, indent=2).encode("utf-8")
    excel_bytes = documents_to_excel_bytes(batch.documents)

    download_cols = st.columns([1, 1, 4])
    download_cols[0].download_button(
        "JSON",
        data=json_bytes,
        file_name="document_extraction.json",
        mime="application/json",
        use_container_width=True,
    )
    download_cols[1].download_button(
        "Excel",
        data=excel_bytes,
        file_name="document_extraction.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    for document in batch.documents:
        with st.container(border=True):
            render_document(document)


st.set_page_config(
    page_title="AI Document Intelligence Engine",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
        max-width: 1220px;
      }
      h1, h2, h3 {
        letter-spacing: 0;
      }
      div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 0.75rem 0.85rem;
      }
      .badge {
        display: inline-flex;
        align-items: center;
        border: 1px solid;
        border-radius: 999px;
        font-size: 0.78rem;
        line-height: 1;
        padding: 0.28rem 0.55rem;
        margin-left: 0.35rem;
        vertical-align: middle;
        white-space: nowrap;
      }
      .source-note {
        color: #475569;
        font-size: 0.92rem;
        margin-top: -0.25rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

settings = get_settings()

with st.sidebar:
    st.header("Controls")
    document_type = st.selectbox("Document type", options=DOCUMENT_TYPES, index=0)
    input_source = st.radio("Input source", options=["Samples", "Upload"], horizontal=True)
    st.divider()
    st.caption(f"Provider: `{settings.llm_provider}`")
    st.caption(f"OCR: `{'enabled' if settings.ocr_enabled else 'disabled'}`")

st.title("AI Document Intelligence Engine")
st.markdown(
    "<p class='source-note'>Extract structured JSON, validate it, inspect confidence, and export results.</p>",
    unsafe_allow_html=True,
)

selected_documents: list[InputDocument] = []
selected_names: list[str] = []

input_cols = st.columns([2, 1])
with input_cols[0]:
    if input_source == "Samples":
        sample_set = st.selectbox("Sample documents", options=list(SAMPLE_SETS.keys()), index=0)
        selected_documents = sample_documents(sample_set)
        selected_names = [document.filename for document in selected_documents]
        preview_tabs = st.tabs(selected_names)
        for tab, document in zip(preview_tabs, selected_documents):
            with tab:
                preview_document(document)
    else:
        files = st.file_uploader(
            "Documents",
            type=SUPPORTED_UPLOADS,
            accept_multiple_files=True,
        )
        selected_documents = uploaded_documents(files or [])
        selected_names = [document.filename for document in selected_documents]

with input_cols[1]:
    st.subheader("Queue")
    if selected_names:
        for index, name in enumerate(selected_names, start=1):
            st.markdown(f"{index}. `{name}`")
    else:
        st.info("No documents selected.")

run_clicked = st.button("Extract documents", type="primary", use_container_width=True)

if run_clicked:
    if not selected_documents:
        st.warning("Select a sample or upload at least one document.")
    else:
        extractor = get_cached_extractor()
        with st.spinner("Extracting structured data"):
            result = extractor.extract_batch(
                selected_documents,
                requested_type=document_type,  # type: ignore[arg-type]
            )
        render_results(result)
elif "last_batch" in st.session_state:
    render_results(st.session_state["last_batch"])
