# Vercel Frontend

Next.js UI for the AI Document Intelligence Engine.

## Local Run

Start the FastAPI backend from the project root:

```powershell
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Start the frontend:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://127.0.0.1:3000`.

## Vercel

Set the Vercel project root directory to:

```text
frontend
```

Add this environment variable:

```env
NEXT_PUBLIC_API_BASE_URL=https://your-fastapi-backend.example.com
```

Deploy with the default Next.js settings.

The frontend never needs `DEEPSEEK_API_KEY` or `OPENAI_API_KEY`. Those stay on the FastAPI backend that the frontend calls through `NEXT_PUBLIC_API_BASE_URL`.
