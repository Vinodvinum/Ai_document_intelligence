# AI Document Intelligence Engine

Production-shaped document extraction system for PDFs, images, invoices, resumes, reports, and plain text. It converts uploaded documents into clean JSON with schema validation, confidence scoring, traceable logs, batch processing, fallback rules, and Excel export.

## Features

- PDF, image, and text upload
- OCR for images and scanned PDFs when Tesseract is available
- LangChain text chunking with a built-in fallback splitter
- DeepSeek, OpenAI, Ollama/local LLM, or offline rule-based extraction
- Pydantic validation for invoice, resume, report, and generic schemas
- Confidence scores for each field plus an overall document score
- Retry logic around LLM extraction with rule-based fallback
- Multi-document batch processing
- Rule engine for missing values and computed fallbacks
- JSON logging with trace IDs in `logs/app.log`
- FastAPI API and Vercel-ready Next.js UI
- Legacy Streamlit UI remains available for local comparison
- Excel export with extraction and validation sheets
- Built-in demo samples for PDF, PNG, JPG, JPEG, WEBP, BMP, TIF, TIFF, TXT, MD, CSV, and JSON

## Project Structure

```text
app/
  api/main.py              FastAPI application
  core/config.py           Environment-based settings
  core/logging_config.py   JSON logging
  services/                Loader, OCR, chunking, LLMs, rules, validation, export
  schemas.py               Pydantic contracts
streamlit_app.py           Streamlit interface
frontend/                  Next.js UI for Vercel
examples/                  Sample documents
tests/                     Unit tests
```

## Demo Samples

The Next.js UI includes sample sets you can run without uploading files:

- Invoice samples: TXT, PDF, PNG, CSV, JSON
- Resume samples: TXT, MD, PDF, PNG, CSV, JSON
- Report samples: TXT, MD, PDF, PNG, CSV, JSON
- Generic samples: TXT, MD, PDF, PNG, CSV, JSON
- Image formats: PNG, JPG, JPEG, WEBP, BMP, TIF, TIFF
- All demo samples

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

For OCR, install the Tesseract binary and make sure it is on your `PATH`. The app still works without it for text PDFs and text files.

If you see errors like `No module named 'pdfplumber'`, `No module named 'pypdf'`, or `No module named 'pypdfium2'`, install the project dependencies in the same Python environment used to run FastAPI:

```powershell
python -m pip install -r requirements.txt
```

## Configure LLM

The project runs without an API key by using the local rule-based fallback.

OpenAI:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4o-mini
```

DeepSeek:

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_key
DEEPSEEK_MODEL=deepseek-chat
```

Ollama:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1
```

Offline fallback:

```env
LLM_PROVIDER=mock
```

## Run

FastAPI:

```powershell
uvicorn app.api.main:app --reload
```

Open API docs at `http://127.0.0.1:8000/docs`.

Next.js UI:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open the Vercel-ready UI at `http://127.0.0.1:3000`.

Legacy Streamlit:

```powershell
streamlit run streamlit_app.py
```

## API Examples

Extract one document:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/extract" `
  -F "document_type=auto" `
  -F "file=@examples/invoice.txt"
```

Batch extraction:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/batch" `
  -F "document_type=auto" `
  -F "files=@examples/invoice.txt" `
  -F "files=@examples/resume.txt" `
  -F "files=@examples/report.txt"
```

Excel export:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/batch/excel" `
  -F "files=@examples/invoice.txt" `
  -F "files=@examples/resume.txt" `
  --output extraction.xlsx
```

## Output Shape

Each document returns:

- `trace_id`: correlation ID used in logs
- `document_type`: detected or requested type
- `data`: clean schema-shaped JSON
- `fields`: values, confidence, evidence, and extraction reason
- `field_confidence`: compact field score map
- `overall_confidence`: aggregate score
- `validation`: Pydantic validation result and missing required fields
- `warnings`: OCR, fallback, retry, and parsing notes
- `metadata`: file type, OCR status, page count, chunks, timing

## Tests

```powershell
pytest
```

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for Vercel frontend plus FastAPI backend deployment steps.
