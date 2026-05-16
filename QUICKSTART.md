# 🚀 Quick Start Guide - DeepSeek Integration

Your API Key: **`sk-6ee8795c1deb4528880fc2275e2bfa9e`**

---

## ⚡ Quick Start (Local Testing)

### 1. Initial Setup

```powershell
# Navigate to project
cd "e:\vin\LLM\AI Document Inteligence Engine"

# Run setup script (copies your DeepSeek key to .env)
powershell -ExecutionPolicy Bypass -File deploy-local.ps1 -Action setup -DeepSeekKey "sk-6ee8795c1deb4528880fc2275e2bfa9e"
```

### 2. Run Everything (Open 3 Terminal Tabs)

**Tab 1 - Backend API:**
```powershell
powershell -ExecutionPolicy Bypass -File deploy-local.ps1 -Action run-api
# Opens: http://127.0.0.1:8000/docs
```

**Tab 2 - Streamlit UI:**
```powershell
powershell -ExecutionPolicy Bypass -File deploy-local.ps1 -Action run-streamlit
# Opens: http://localhost:8501
```

**Tab 3 - Next.js Frontend:**
```powershell
powershell -ExecutionPolicy Bypass -File deploy-local.ps1 -Action run-frontend
# Opens: http://localhost:3000
```

### 3. Test the Extraction

- Open http://localhost:3000 (Next.js)
- Click "Samples" → "Invoice samples"
- Click "Extract documents"
- Results appear with DeepSeek extraction ✅

---

## 🌐 Deploy to Production

### Backend: Render

```
1. Go to https://render.com → New Web Service
2. Select Ai_document_intelligence repo
3. Settings:
   - Build: pip install -r requirements.txt
   - Start: uvicorn app.api.main:app --host 0.0.0.0 --port $PORT

4. Environment Variables:
   LLM_PROVIDER=deepseek
   DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
   DEEPSEEK_MODEL=deepseek-chat
   DEEPSEEK_BASE_URL=https://api.deepseek.com
   OCR_ENABLED=true

5. Deploy → Get URL (e.g., https://your-api.onrender.com)
```

### Frontend: Vercel

```
1. Go to https://vercel.com → Add New Project
2. Select Ai_document_intelligence repo
3. Root Directory: frontend
4. Environment Variable:
   NEXT_PUBLIC_API_BASE_URL=https://your-api.onrender.com

5. Deploy → Get URL (e.g., https://your-app.vercel.app)
```

### Streamlit: Streamlit Cloud

```
1. Go to https://streamlit.io/cloud
2. New app → Ai_document_intelligence repo
3. Main file: streamlit_app.py
4. Settings → Secrets:
   LLM_PROVIDER=deepseek
   DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
   DEEPSEEK_MODEL=deepseek-chat
   DEEPSEEK_BASE_URL=https://api.deepseek.com

5. Deploy
```

---

## 📡 API Usage Examples

### Extract Single Document

```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -F "document_type=invoice" \
  -F "file=@examples/invoice.txt"
```

### Batch Extract

```bash
curl -X POST "http://127.0.0.1:8000/batch" \
  -F "document_type=auto" \
  -F "files=@examples/invoice.txt" \
  -F "files=@examples/resume.txt"
```

### Export to Excel

```bash
curl -X POST "http://127.0.0.1:8000/batch/excel" \
  -F "files=@examples/invoice.txt" \
  --output results.xlsx
```

### Call DeepSeek Directly (Python)

```python
import requests

response = requests.post(
    "https://api.deepseek.com/chat/completions",
    headers={
        "Authorization": "Bearer sk-6ee8795c1deb4528880fc2275e2bfa9e",
        "Content-Type": "application/json"
    },
    json={
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": "Extract: Invoice #123, $500"}],
        "temperature": 0
    }
)
print(response.json())
```

### Call DeepSeek Directly (JavaScript)

```javascript
const response = await fetch('https://api.deepseek.com/chat/completions', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer sk-6ee8795c1deb4528880fc2275e2bfa9e',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    model: 'deepseek-chat',
    messages: [{ role: 'user', content: 'Extract: Invoice #123, $500' }],
    temperature: 0
  })
});
console.log(await response.json());
```

---

## 📋 Environment Variables Summary

| Where | Variable | Value |
|-------|----------|-------|
| Backend (.env) | `LLM_PROVIDER` | `deepseek` |
| Backend (.env) | `DEEPSEEK_API_KEY` | `sk-6ee8795c1deb4528880fc2275e2bfa9e` |
| Backend (.env) | `DEEPSEEK_MODEL` | `deepseek-chat` |
| Backend (.env) | `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| Backend (.env) | `OCR_ENABLED` | `true` |
| **Frontend (Vercel)** | `NEXT_PUBLIC_API_BASE_URL` | `https://your-backend.com` |

⚠️ **NEVER put `DEEPSEEK_API_KEY` in Vercel or frontend!**

---

## 🔗 Your URLs (After Deployment)

```
Local Development:
  Backend: http://127.0.0.1:8000
  Docs: http://127.0.0.1:8000/docs
  Streamlit: http://localhost:8501
  Frontend: http://localhost:3000

Production (Example):
  Backend: https://your-api.onrender.com
  Frontend: https://your-app.vercel.app
  Streamlit: https://your-streamlit.streamlit.app
```

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError` | Run: `pip install -r requirements.txt` |
| Backend not starting | Check `.env` file exists with DEEPSEEK_API_KEY |
| Frontend can't reach API | Verify `NEXT_PUBLIC_API_BASE_URL` in Vercel matches backend URL |
| Streamlit secrets not working | Re-deploy after adding secrets |
| DeepSeek API errors | Check key `sk-6ee8795c1deb4528880fc2275e2bfa9e` is correct at https://platform.deepseek.com |

---

## 📚 More Information

- Full deployment guide: [DEPLOYMENT_SETUP_GUIDE.md](DEPLOYMENT_SETUP_GUIDE.md)
- Backend docs: [DEPLOYMENT.md](DEPLOYMENT.md)
- API reference: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- GitHub repo: [https://github.com/Vinodvinum/Ai_document_intelligence](https://github.com/Vinodvinum/Ai_document_intelligence)

---

## ✅ Checklist

- [ ] Run `deploy-local.ps1 -Action setup`
- [ ] Start Backend API (Tab 1)
- [ ] Start Streamlit UI (Tab 2)
- [ ] Start Next.js Frontend (Tab 3)
- [ ] Test at http://localhost:3000
- [ ] Deploy Backend to Render
- [ ] Deploy Frontend to Vercel
- [ ] Add environment variables to Vercel
- [ ] Test production URLs

