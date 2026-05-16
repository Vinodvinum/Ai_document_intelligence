# 📚 Complete Deployment & Integration Guide

**Your DeepSeek API Key:** `sk-6ee8795c1deb4528880fc2275e2bfa9e`  
**Repository:** https://github.com/Vinodvinum/Ai_document_intelligence

---

## 📖 Documentation Index

### Quick References
1. **[QUICKSTART.md](QUICKSTART.md)** ← **START HERE** (5-minute setup)
   - Local testing setup
   - Production deployment links
   - Quick API examples

2. **[DEPLOYMENT_SETUP_GUIDE.md](DEPLOYMENT_SETUP_GUIDE.md)** (Comprehensive guide)
   - Step-by-step Render/Railway/Fly.io setup
   - Vercel frontend deployment
   - Streamlit Cloud deployment
   - Complete API usage examples

3. **[DEPLOYMENT.md](DEPLOYMENT.md)** (Technical reference)
   - Environment configuration
   - Docker deployment
   - Production notes

4. **[deploy-local.ps1](deploy-local.ps1)** (Automation script)
   - One-command setup
   - Local development automation

---

## 🎯 Choose Your Path

### Path 1: Test Locally (5 minutes)
```powershell
# Copy-paste this:
cd "e:\vin\LLM\AI Document Inteligence Engine"
powershell -ExecutionPolicy Bypass -File deploy-local.ps1 -Action setup -DeepSeekKey "sk-6ee8795c1deb4528880fc2275e2bfa9e"
```

Then open 3 terminals and run:
- Terminal 1: `powershell -File deploy-local.ps1 -Action run-api`
- Terminal 2: `powershell -File deploy-local.ps1 -Action run-streamlit`
- Terminal 3: `powershell -File deploy-local.ps1 -Action run-frontend`

Visit: http://localhost:3000

---

### Path 2: Deploy Backend to Production (10 minutes)

**Choose one:**

#### Option A: Render
1. Go to https://render.com
2. New Web Service → Connect GitHub repo `Vinodvinum/Ai_document_intelligence`
3. Add these Environment Variables:
```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
OCR_ENABLED=true
```
4. Deploy
5. Note your URL: `https://your-api.onrender.com`

#### Option B: Railway
1. Go to https://railway.app
2. New Project → Deploy from GitHub
3. Select repo, add same env vars as above
4. Deploy

#### Option C: Fly.io
1. Install `flyctl`
2. Run: `fly launch`
3. Update `fly.toml` with env vars
4. Run: `fly deploy`

---

### Path 3: Deploy Frontend to Vercel (5 minutes)

1. Go to https://vercel.com
2. Add New Project → Select `Ai_document_intelligence`
3. Root Directory: `frontend`
4. Add Environment Variable:
```
NEXT_PUBLIC_API_BASE_URL=https://your-api.onrender.com
```
(Replace with your actual backend URL from Path 2)
5. Deploy
6. Visit your Vercel URL

---

### Path 4: Deploy Streamlit (5 minutes)

1. Go to https://streamlit.io/cloud
2. New App → Select repo
3. Main file: `streamlit_app.py`
4. Go to Settings → Secrets and add:
```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-6ee8795c1deb4528880fc2275e2bfa9e
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
```
5. Deploy

---

## 🔌 Direct API Usage

### Call the Backend Directly

**Extract from file:**
```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -F "document_type=invoice" \
  -F "file=@examples/invoice.txt"
```

**Batch extraction:**
```bash
curl -X POST "http://127.0.0.1:8000/batch" \
  -F "document_type=auto" \
  -F "files=@examples/invoice.txt" \
  -F "files=@examples/resume.txt"
```

**Export to Excel:**
```bash
curl -X POST "http://127.0.0.1:8000/batch/excel" \
  -F "files=@examples/invoice.txt" \
  --output results.xlsx
```

---

### Call DeepSeek API Directly

#### Python
```python
import requests

DEEPSEEK_KEY = "sk-6ee8795c1deb4528880fc2275e2bfa9e"

response = requests.post(
    "https://api.deepseek.com/chat/completions",
    headers={
        "Authorization": f"Bearer {DEEPSEEK_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "model": "deepseek-chat",  # or "deepseek-reasoner"
        "messages": [
            {"role": "user", "content": "Extract invoice data from: [content]"}
        ],
        "temperature": 0
    }
)

print(response.json())
```

#### JavaScript/Node.js
```javascript
const DEEPSEEK_KEY = "sk-6ee8795c1deb4528880fc2275e2bfa9e";

const response = await fetch('https://api.deepseek.com/chat/completions', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${DEEPSEEK_KEY}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    model: 'deepseek-chat',  // or 'deepseek-reasoner'
    messages: [
      { role: 'user', content: 'Extract invoice data from: [content]' }
    ],
    temperature: 0
  })
});

console.log(await response.json());
```

#### cURL
```bash
curl -X POST 'https://api.deepseek.com/chat/completions' \
  -H 'Authorization: Bearer sk-6ee8795c1deb4528880fc2275e2bfa9e' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "deepseek-chat",
    "messages": [
      {"role": "user", "content": "Extract invoice data"}
    ]
  }'
```

---

## 📊 Deployment Status Matrix

| Component | Local | Render | Railway | Vercel | Streamlit |
|-----------|-------|--------|---------|--------|-----------|
| Backend API | ✅ | ✅ | ✅ | ❌ | - |
| Frontend | ✅ | - | - | ✅ | - |
| Streamlit UI | ✅ | ✅ | ✅ | - | ✅ |
| DeepSeek Access | ✅ | ✅ | ✅ | ❌* | ✅ |

*Vercel frontend only calls your backend, which has DeepSeek access.

---

## 🔐 Security Checklist

- [ ] DeepSeek key in `.env` (local only, never commit)
- [ ] DeepSeek key in backend environment variables (Render/Railway/Streamlit)
- [ ] DeepSeek key **NOT** in Vercel environment
- [ ] Vercel only has `NEXT_PUBLIC_API_BASE_URL`
- [ ] Backend repo is private or public but `.env` is in `.gitignore`
- [ ] Rotate key if ever exposed: https://platform.deepseek.com/api_keys

---

## 🎯 Typical Production Setup

```
┌─────────────────────────────────────────────────────────────┐
│                    Your Users                               │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────┐
│  Vercel Frontend                 │
│  https://your-app.vercel.app     │
│  (NEXT_PUBLIC_API_BASE_URL set)  │
└──────────────┬───────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│  FastAPI Backend (Render/Railway)    │
│  https://your-api.onrender.com       │
│  (DeepSeek key set here)             │
└──────────────┬──────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│  DeepSeek API                        │
│  https://api.deepseek.com            │
│  (Using key: sk-6ee8795c1deb4...)    │
└──────────────────────────────────────┘
```

---

## 📱 Use Cases

### Use Case 1: Invoice Processing
```
1. Upload invoice (PDF/Image/Text)
2. Backend extracts with DeepSeek
3. Returns: Amount, Vendor, Date, etc.
4. Export to Excel
```

### Use Case 2: Resume Parsing
```
1. Upload resume (TXT/PDF/MD)
2. Backend extracts with DeepSeek
3. Returns: Name, Email, Experience, Skills
4. Validate and store
```

### Use Case 3: Report Analysis
```
1. Upload report
2. Backend extracts with DeepSeek
3. Returns: Summary, Key Points, Metrics
4. Generate insights
```

### Use Case 4: Generic Document Processing
```
1. Upload any document
2. Backend auto-detects type
3. Extracts with DeepSeek
4. Confidence scores for validation
```

---

## 🆘 Troubleshooting

### Backend won't start
```powershell
# Check Python installation
python --version

# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Check .env file
Get-Content .env | Select-String "DEEPSEEK_API_KEY"
```

### Frontend can't reach backend
```javascript
// Check in browser console (F12)
console.log(process.env.NEXT_PUBLIC_API_BASE_URL)

// Should show your backend URL without trailing slash
// Example: http://127.0.0.1:8000
```

### DeepSeek API returning errors
```
1. Verify key: sk-6ee8795c1deb4528880fc2275e2bfa9e
2. Check account balance: https://platform.deepseek.com/usage
3. Try model: deepseek-chat (before deepseek-reasoner)
4. Check rate limits in DeepSeek docs
```

### Streamlit secrets not loading
```
1. Re-deploy after adding secrets
2. Check .streamlit/secrets.toml exists locally
3. Use same variable names as .env
```

---

## 🔗 Quick Links

| Resource | URL |
|----------|-----|
| GitHub Repository | https://github.com/Vinodvinum/Ai_document_intelligence |
| DeepSeek Platform | https://platform.deepseek.com |
| DeepSeek API Keys | https://platform.deepseek.com/api_keys |
| Render | https://render.com |
| Railway | https://railway.app |
| Fly.io | https://fly.io |
| Vercel | https://vercel.com |
| Streamlit Cloud | https://streamlit.io/cloud |

---

## 📞 Support

| Issue | Check |
|-------|-------|
| API not responding | Verify backend is running: `http://127.0.0.1:8000/docs` |
| Frontend errors | Check browser console: `F12` → Console tab |
| Extraction fails | Check logs: `tail -f logs/app.log` |
| DeepSeek issues | Check account: `https://platform.deepseek.com/usage` |

---

## ✨ Next Steps

1. **Start here:** [QUICKSTART.md](QUICKSTART.md)
2. **Need details?** [DEPLOYMENT_SETUP_GUIDE.md](DEPLOYMENT_SETUP_GUIDE.md)
3. **Deploy now:** Follow Path 2-3 above
4. **Customize:** Modify extraction logic in `app/services/extractor.py`
5. **Monitor:** Check logs in `logs/app.log`

---

**Happy deploying! 🚀**

