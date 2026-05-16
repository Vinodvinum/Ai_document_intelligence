# Deployed URLs - AI Document Intelligence

## Deployment Summary

Deployed on: May 16, 2026

---

## Backend (Render)

- **URL**: https://ai-document-intelligence-3d93.onrender.com
- **Docs**: https://ai-document-intelligence-3d93.onrender.com/docs
- **Health**: https://ai-document-intelligence-3d93.onrender.com/health
- **Platform**: Render (Free tier)
- **Runtime**: Python 3
- **Build Command**: pip install -r requirements.txt
- **Start Command**: uvicorn app.api.main:app --host 0.0.0.0 --port $PORT
- **Status**: LIVE

## Frontend (Vercel)

- **URL**: https://ai-document-intelligence-two.vercel.app
- **Platform**: Vercel (Hobby)
- **Framework**: Next.js
- **Root Directory**: frontend/
- **Status**: LIVE

## Streamlit Cloud

- **URL**: https://aidocumentintelligence-cviugxs5rpdfczaoy7xjjk.streamlit.app
- **Platform**: Streamlit Cloud
- **Main file**: streamlit_app.py
- **Branch**: main
- **Status**: LIVE

---

## Environment Variables Used

| Variable | Value |
|---|---|
| DEEPSEEK_API_KEY | sk-6ee8795c1deb4528880fc2275e2bfa9e |
| DEEPSEEK_MODEL | deepseek-chat |
| DEEPSEEK_BASE_URL | https://api.deepseek.com |
| NEXT_PUBLIC_API_BASE_URL | https://ai-document-intelligence-3d93.onrender.com |

---

## Deployment Status

- Backend (Render): SUCCESS - Health check returns {"status":"ok"}
- Frontend (Vercel): SUCCESS - App loaded and functional
- Streamlit Cloud: SUCCESS - App deployed and running

## Notes

- Free Render instances spin down after inactivity (50s cold start)
- All three services are interconnected
- Frontend communicates with backend via NEXT_PUBLIC_API_BASE_URL
- Streamlit app uses DeepSeek API directly via secrets
