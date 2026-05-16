# Complete Deployment Setup Guide

Your DeepSeek API Key: `sk-6ee8795c1deb4528880fc2275e2bfa9e`

## 1. Deploy FastAPI Backend (Render, Railway, or Fly.io)

### Option A: Deploy on Render

1. Go to https://render.com and sign up
2. Click **New +** → **Web Service**
3. Connect your GitHub repository: `https://github.com/Vinodvinum/Ai_document_intelligence`
4. Fill in:
   - **Name**: `ai-document-extraction-api`
   - **Environment**: `Python 3.11`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.api.main:app --host 0.0.0.0 --port $PORT`

5. Click **Advanced** and add these Environment Variables:
```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
LOG_LEVEL=INFO
```

6. Click **Create Web Service**
7. Wait ~2-3 minutes for deployment
8. Your backend URL will be: `https://ai-document-extraction-api.onrender.com`
9. Test it: Open `https://ai-document-extraction-api.onrender.com/docs`

### Option B: Deploy on Railway

1. Go to https://railway.app and sign up
2. Click **New Project** → **Deploy from GitHub**
3. Select `Ai_document_intelligence` repository
4. Click **Add Variables** and paste:
```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
LOG_LEVEL=INFO
```

5. Go to **Settings** → **Build** → set:
   - **Root Directory**: `.`
   - **Start Command**: `uvicorn app.api.main:app --host 0.0.0.0 --port $PORT`

6. Deploy and get your backend URL from the Railway dashboard

### Option C: Deploy on Fly.io

1. Install Fly CLI: `curl -L https://fly.io/install.sh | sh`
2. Clone and navigate to your repo:
```powershell
git clone https://github.com/Vinodvinum/Ai_document_intelligence
cd "Ai Document Inteligence Engine"
```

3. Create `fly.toml`:
```toml
app = "ai-document-extraction-api"
primary_region = "sjc"

[build]
  builder = "paketobuildpacks"

[env]
  LLM_PROVIDER = "deepseek"
  DEEPSEEK_API_KEY = "sk-6ee8795c1deb4528880fc2275e2bfa9e"
  DEEPSEEK_MODEL = "deepseek-chat"
  DEEPSEEK_BASE_URL = "https://api.deepseek.com"
  OCR_ENABLED = "true"
  LOG_LEVEL = "INFO"

[http_service]
  internal_port = 8000

[[services]]
  protocol = "tcp"
  internal_port = 8000
  processes = ["app"]

  [services.concurrency]
    type = "connections"
    hard_limit = 512
    soft_limit = 480
```

4. Deploy:
```powershell
fly auth login
fly launch
fly deploy
```

5. Your backend URL: `https://ai-document-extraction-api.fly.dev`

---

## 2. Deploy Next.js Frontend on Vercel

### Prerequisites
- Backend URL from Step 1 (e.g., `https://ai-document-extraction-api.onrender.com`)

### Steps

1. Go to https://vercel.com and sign up with GitHub
2. Click **Add New...** → **Project**
3. Select `Ai_document_intelligence` repository
4. Click **Configure** and set:
   - **Framework Preset**: Next.js
   - **Root Directory**: `frontend`
5. Under **Environment Variables**, add:
```
NEXT_PUBLIC_API_BASE_URL=https://ai-document-extraction-api.onrender.com
```
(Replace with your actual backend URL from Step 1)

6. Click **Deploy**
7. Your frontend URL will be shown (e.g., `https://your-app.vercel.app`)

### Test the Frontend
- Open your Vercel URL
- Click **Samples** tab and try "Invoice samples" or any demo
- Click **Extract documents**
- Results should appear with DeepSeek extraction

---

## 3. Deploy Streamlit Locally or on Streamlit Cloud

### Option A: Run Locally

```powershell
# Clone the repo
git clone https://github.com/Vinodvinum/Ai_document_intelligence
cd "Ai Document Inteligence Engine"

# Create environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Create .env with your DeepSeek key
$env_content = @"
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
LOG_LEVEL=INFO
"@
$env_content | Out-File -Encoding utf8 .env

# Run Streamlit
streamlit run streamlit_app.py
```

Open `http://localhost:8501`

### Option B: Deploy on Streamlit Cloud

1. Go to https://streamlit.io/cloud
2. Sign up with GitHub
3. Click **New app** and select:
   - Repository: `Vinodvinum/Ai_document_intelligence`
   - Branch: `main`
   - Main file path: `streamlit_app.py`

4. Click **Deploy**
5. Go to **Settings** (gear icon) → **Secrets** and paste:
```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
LOG_LEVEL=INFO
```

6. Your app URL: `https://your-username-ai-document-intelligence.streamlit.app`

---

## 4. API Usage Examples

### A. Extract a Single Document

```bash
# Using curl (Windows PowerShell)
$filePath = "examples/invoice.txt"
$apiUrl = "https://ai-document-extraction-api.onrender.com/extract"

curl.exe -X POST "$apiUrl" `
  -F "document_type=invoice" `
  -F "file=@$filePath" `
  -H "Accept: application/json"
```

### B. Batch Extract Multiple Documents

```bash
$apiUrl = "https://ai-document-extraction-api.onrender.com/batch"

curl.exe -X POST "$apiUrl" `
  -F "document_type=auto" `
  -F "files=@examples/invoice.txt" `
  -F "files=@examples/resume.txt" `
  -F "files=@examples/report.txt" `
  -H "Accept: application/json"
```

### C. Export to Excel

```bash
$apiUrl = "https://ai-document-extraction-api.onrender.com/batch/excel"

curl.exe -X POST "$apiUrl" `
  -F "files=@examples/invoice.txt" `
  -F "files=@examples/resume.txt" `
  --output extraction.xlsx
```

### D. Direct DeepSeek API Call (Python)

```python
import requests
import json

DEEPSEEK_API_KEY = "sk-6ee8795c1deb4528880fc2275e2bfa9e"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

def call_deepseek(user_message: str, model: str = "deepseek-chat"):
    """Call DeepSeek API directly"""
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,  # or "deepseek-reasoner" for R1
        "messages": [{"role": "user", "content": user_message}],
        "temperature": 0,
    }
    
    response = requests.post(
        f"{DEEPSEEK_BASE_URL}/chat/completions",
        headers=headers,
        json=payload
    )
    
    return response.json()

# Example usage
result = call_deepseek("Extract invoice details from: Invoice #12345, Amount: $500")
print(json.dumps(result, indent=2))
```

### E. Direct DeepSeek API Call (JavaScript/Node.js)

```javascript
const DEEPSEEK_API_KEY = "sk-6ee8795c1deb4528880fc2275e2bfa9e";
const DEEPSEEK_BASE_URL = "https://api.deepseek.com";

async function callDeepSeek(userMessage, model = "deepseek-chat") {
  const response = await fetch(`${DEEPSEEK_BASE_URL}/chat/completions`, {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${DEEPSEEK_API_KEY}`,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: model, // or "deepseek-reasoner" for R1
      messages: [{ role: "user", content: userMessage }],
      temperature: 0
    })
  });

  const data = await response.json();
  return data;
}

// Example usage
callDeepSeek("Extract invoice details from: Invoice #12345, Amount: $500")
  .then(result => console.log(JSON.stringify(result, null, 2)))
  .catch(err => console.error(err));
```

### F. Using Your Frontend App

**Option 1: Via Vercel Frontend**
- Open `https://your-app.vercel.app`
- Upload a PDF, image, or text file
- Select document type (auto, invoice, resume, report, generic)
- Click **Extract**
- Download as JSON or Excel

**Option 2: Via Streamlit App**
- Open `http://localhost:8501` or your Streamlit Cloud URL
- Select sample documents or upload files
- Click **Extract documents**
- View results in tabs (JSON, Validation, Evidence, Metadata)
- Download JSON or Excel

---

## 5. Environment Variables Reference

| Variable | Value | Used By |
|----------|-------|---------|
| `LLM_PROVIDER` | `deepseek` | Backend |
| `DEEPSEEK_API_KEY` | `sk-6ee8795c1deb4528880fc2275e2bfa9e` | Backend only |
| `DEEPSEEK_MODEL` | `deepseek-chat` or `deepseek-reasoner` | Backend |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | Backend |
| `OCR_ENABLED` | `true` | Backend |
| `LOG_LEVEL` | `INFO` | Backend |
| `NEXT_PUBLIC_API_BASE_URL` | `https://your-backend-url.com` | Frontend (Vercel) |

---

## 6. Quick Reference: Your Deployment URLs

Once deployed, save these:

```
Backend API: https://ai-document-extraction-api.onrender.com
API Docs: https://ai-document-extraction-api.onrender.com/docs
Frontend: https://your-app.vercel.app
Streamlit: http://localhost:8501
DeepSeek Key: sk-6ee8795c1deb4528880fc2275e2bfa9e
```

---

## 7. Troubleshooting

### Backend not responding
- Check Render/Railway/Fly.io dashboard for errors
- Verify `DEEPSEEK_API_KEY` is set correctly
- Check `LOG_LEVEL=INFO` logs in platform dashboard

### Frontend can't reach backend
- Verify `NEXT_PUBLIC_API_BASE_URL` in Vercel matches your backend URL
- Check browser console (F12) for CORS errors
- Ensure backend URL ends without trailing slash

### Streamlit secrets not working
- Re-deploy after adding secrets
- Check `.streamlit/secrets.toml` locally has the same variables

### DeepSeek API errors
- Verify key `sk-6ee8795c1deb4528880fc2275e2bfa9e` is correct
- Check your DeepSeek account balance at https://platform.deepseek.com/usage
- Try model `deepseek-chat` first before `deepseek-reasoner`

---

## 8. Security Notes

⚠️ **CRITICAL**: 
- `DEEPSEEK_API_KEY` should **NEVER** appear in:
  - Vercel environment (frontend)
  - Client-side code
  - GitHub public commits
- Store it **ONLY** in:
  - Backend (Render/Railway/Fly.io) environment settings
  - Streamlit Cloud secrets
  - Local `.env` file (not committed)

If the key is ever exposed, rotate it at https://platform.deepseek.com/api_keys

