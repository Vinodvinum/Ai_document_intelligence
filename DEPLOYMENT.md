# Deployment

## 1. Prepare Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PDF extraction shows `No module named 'pdfplumber'`, `No module named 'pypdf'`, or `No module named 'pypdfium2'`, the server is running in a Python environment where dependencies were not installed. Re-run:

```powershell
python -m pip install -r requirements.txt
```

Set your production environment variables:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4o-mini
OCR_ENABLED=true
LOG_LEVEL=INFO
```

For DeepSeek instead:

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_key
DEEPSEEK_MODEL=deepseek-chat
OCR_ENABLED=true
LOG_LEVEL=INFO
```

The app can also run with `LLM_PROVIDER=mock` for demos without an API key.

Never put `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`, or any provider secret in the Vercel frontend. Keep LLM keys only on the FastAPI backend.

## 1.1 DeepSeek Setup

Use DeepSeek on the backend by setting these variables in the backend environment manager of your host:

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_backend_secret
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
```

If you want reasoning-focused output, switch `DEEPSEEK_MODEL` to `deepseek-reasoner`.

The frontend, Streamlit UI, and other client apps should never receive the DeepSeek key directly. They should call the FastAPI backend only.

## 2. Run Locally Before Deploying

API:

```powershell
uvicorn app.api.main:app --host 0.0.0.0 --port 8000
```

Next.js UI:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Legacy Streamlit UI:

```powershell
streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 8501
```

Verify:

- API docs: `http://127.0.0.1:8000/docs`
- Next.js UI: `http://127.0.0.1:3000`
- Legacy Streamlit UI: `http://127.0.0.1:8501`

The Next.js UI includes built-in invoice, resume, report, and generic samples for PDF, image, text, markdown, CSV, and JSON.

## 3. Deploy FastAPI Backend On Render Or Railway

Push the project to GitHub, then create a new web service.

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
uvicorn app.api.main:app --host 0.0.0.0 --port $PORT
```

Add environment variables from `.env.example`, especially:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4o-mini
OCR_ENABLED=true
```

DeepSeek backend variables for Render, Railway, Fly.io, or any other backend host:

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_backend_secret
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
```

After deploy, open:

```text
https://your-api-domain/docs
```

## 4. Deploy Next.js UI On Vercel

Push the project to GitHub and create a new Vercel project.

Project root directory:

```text
frontend
```

Build settings:

```text
Framework Preset: Next.js
Build Command: npm run build
Install Command: npm install
Output Directory: .next
```

Add this frontend environment variable:

```env
NEXT_PUBLIC_API_BASE_URL=https://your-fastapi-backend.example.com
```

Do not add LLM API keys to Vercel unless you move extraction into a private server route. This frontend calls your FastAPI backend, so the backend owns `DEEPSEEK_API_KEY` or `OPENAI_API_KEY`.

If you want the Vercel app to use DeepSeek, point it at the FastAPI backend that already has `LLM_PROVIDER=deepseek` set. The browser app only needs `NEXT_PUBLIC_API_BASE_URL`.

## 5. Optional Legacy Streamlit Cloud

Use `streamlit_app.py` as the main file only if you still want to deploy the older local UI.

For Streamlit Cloud or a self-hosted Streamlit deployment, set the same backend environment variables as the API host and run the app with:

```powershell
streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 8501
```

If Streamlit is the only thing you deploy, it still reads the same backend settings from the environment, including `LLM_PROVIDER=deepseek` and `DEEPSEEK_API_KEY`.

## 6. Deploy Backend With Docker

Build:

```bash
docker build -t ai-document-intelligence .
```

Run API:

```bash
docker run --env-file .env -p 8000:8000 ai-document-intelligence
```

Run Streamlit UI from the same image:

```bash
docker run --env-file .env -p 8501:8501 ai-document-intelligence \
  streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 8501
```

## 7. Production Notes

- Use `LLM_PROVIDER=deepseek`, `LLM_PROVIDER=openai`, or `LLM_PROVIDER=ollama` for real LLM extraction.
- Keep `LLM_PROVIDER=mock` only for demos and offline testing.
- Install Tesseract on the server if you need OCR for images or scanned PDFs.
- Store API keys in the platform's environment variable manager, not in `.env`.
- Check `logs/app.log` for trace IDs, retry attempts, warnings, and extraction status.

## 8. Quick Deployment Matrix

- FastAPI backend: Render, Railway, Fly.io, Docker, or any Python host.
- Next.js frontend: Vercel, with `NEXT_PUBLIC_API_BASE_URL` pointing to the backend.
- Streamlit UI: Streamlit Community Cloud or any Python host that can run Streamlit.
- DeepSeek API key: backend only, never in the browser or public frontend environment.
