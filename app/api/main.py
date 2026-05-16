from __future__ import annotations

from functools import lru_cache
from io import BytesIO

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.core.config import Settings, get_settings
from app.core.logging_config import configure_logging
from app.schemas import BatchExtractionResponse, DOCUMENT_SCHEMAS, ExtractedDocument, RequestedDocumentType
from app.services.excel_export import documents_to_excel_bytes
from app.services.extractor import DocumentExtractor, InputDocument

settings = get_settings()
configure_logging(settings)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="LLM-powered document extraction API with schema validation and confidence scoring.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache
def get_extractor() -> DocumentExtractor:
    return DocumentExtractor(get_settings())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.get("/schemas")
def schemas() -> dict[str, dict]:
    return {name: schema.model_json_schema() for name, schema in DOCUMENT_SCHEMAS.items()}


@app.post("/extract", response_model=ExtractedDocument)
async def extract_document(
    file: UploadFile = File(...),
    document_type: RequestedDocumentType = Form("auto"),
) -> ExtractedDocument:
    content = await _read_upload(file, settings)
    return get_extractor().extract_file(
        content,
        file.filename or "document",
        file.content_type,
        requested_type=document_type,
    )


@app.post("/batch", response_model=BatchExtractionResponse)
async def extract_batch(
    files: list[UploadFile] = File(...),
    document_type: RequestedDocumentType = Form("auto"),
) -> BatchExtractionResponse:
    documents = [
        InputDocument(
            content=await _read_upload(file, settings),
            filename=file.filename or "document",
            mime_type=file.content_type,
        )
        for file in files
    ]
    return get_extractor().extract_batch(documents, requested_type=document_type)


@app.post("/extract/excel")
async def extract_document_excel(
    file: UploadFile = File(...),
    document_type: RequestedDocumentType = Form("auto"),
) -> StreamingResponse:
    result = await extract_document(file, document_type)
    return _excel_response([result], "document_extraction.xlsx")


@app.post("/batch/excel")
async def extract_batch_excel(
    files: list[UploadFile] = File(...),
    document_type: RequestedDocumentType = Form("auto"),
) -> StreamingResponse:
    result = await extract_batch(files, document_type)
    return _excel_response(result.documents, "batch_extraction.xlsx")


async def _read_upload(file: UploadFile, current_settings: Settings) -> bytes:
    content = await file.read()
    max_bytes = current_settings.upload_max_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds upload limit of {current_settings.upload_max_mb} MB.",
        )
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    return content


def _excel_response(documents: list[ExtractedDocument], filename: str) -> StreamingResponse:
    data = documents_to_excel_bytes(documents)
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(
        BytesIO(data),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )
