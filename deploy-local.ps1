#!/usr/bin/env pwsh
# AI Document Intelligence Engine - Quick Setup Script
# Usage: powershell -ExecutionPolicy Bypass -File deploy-local.ps1

param(
    [string]$Action = "setup",  # setup, run-api, run-streamlit, run-frontend, clean
    [string]$DeepSeekKey = "sk-6ee8795c1deb4528880fc2275e2bfa9e"
)

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPath = Join-Path $ProjectRoot ".venv"
$EnvFile = Join-Path $ProjectRoot ".env"

Write-Host "🚀 AI Document Intelligence Engine - Deployment Helper" -ForegroundColor Cyan
Write-Host "=" * 60

function Setup-Environment {
    Write-Host "`n📦 Setting up Python virtual environment..." -ForegroundColor Yellow
    
    if (Test-Path $VenvPath) {
        Write-Host "Virtual environment already exists at $VenvPath" -ForegroundColor Green
    } else {
        python -m venv $VenvPath
        Write-Host "✅ Virtual environment created" -ForegroundColor Green
    }
    
    Write-Host "`n📥 Activating virtual environment..." -ForegroundColor Yellow
    & "$VenvPath\Scripts\Activate.ps1"
    
    Write-Host "`n📚 Installing dependencies..." -ForegroundColor Yellow
    pip install -q -r "$ProjectRoot\requirements.txt"
    Write-Host "✅ Dependencies installed" -ForegroundColor Green
    
    Write-Host "`n📝 Creating .env file..." -ForegroundColor Yellow
    if (Test-Path $EnvFile) {
        Write-Host ".env already exists. Backing up to .env.backup" -ForegroundColor Yellow
        Copy-Item $EnvFile "$EnvFile.backup" -Force
    }
    
    @"
APP_NAME=AI Document Intelligence Engine
LOG_LEVEL=INFO

LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=$DeepSeekKey
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com

OCR_ENABLED=true
MIN_PDF_TEXT_CHARS=80
MAX_PAGES_OCR=10
EXTRACTION_TEMPERATURE=0
MAX_RETRIES=2
CHUNK_SIZE=3500
CHUNK_OVERLAP=250
MAX_LLM_CHARS=18000

UPLOAD_MAX_MB=50
"@ | Out-File -Encoding UTF8 -FilePath $EnvFile
    
    Write-Host "✅ .env file created with DeepSeek configuration" -ForegroundColor Green
    Write-Host "   Location: $EnvFile" -ForegroundColor Gray
    
    Write-Host "`n✨ Setup complete!" -ForegroundColor Green
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  - Run FastAPI backend:     powershell -File deploy-local.ps1 -Action run-api"
    Write-Host "  - Run Streamlit UI:        powershell -File deploy-local.ps1 -Action run-streamlit"
    Write-Host "  - Run Next.js frontend:    cd frontend && npm install && npm run dev"
}

function Run-API {
    Write-Host "`n🔌 Starting FastAPI backend..." -ForegroundColor Yellow
    
    & "$VenvPath\Scripts\Activate.ps1"
    
    Write-Host "`nBackend will be available at:" -ForegroundColor Cyan
    Write-Host "  - API: http://127.0.0.1:8000" -ForegroundColor Green
    Write-Host "  - Docs: http://127.0.0.1:8000/docs" -ForegroundColor Green
    Write-Host "  - ReDoc: http://127.0.0.1:8000/redoc" -ForegroundColor Green
    Write-Host "`nPress Ctrl+C to stop" -ForegroundColor Yellow
    
    uvicorn app.api.main:app --reload --host 127.0.0.1 --port 8000
}

function Run-Streamlit {
    Write-Host "`n🎨 Starting Streamlit UI..." -ForegroundColor Yellow
    
    & "$VenvPath\Scripts\Activate.ps1"
    
    Write-Host "`nStreamlit will be available at:" -ForegroundColor Cyan
    Write-Host "  - http://localhost:8501" -ForegroundColor Green
    Write-Host "`nPress Ctrl+C to stop" -ForegroundColor Yellow
    
    streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
}

function Run-Frontend {
    Write-Host "`n🌐 Starting Next.js frontend..." -ForegroundColor Yellow
    
    $FrontendPath = Join-Path $ProjectRoot "frontend"
    
    if (-not (Test-Path (Join-Path $FrontendPath "node_modules"))) {
        Write-Host "📦 Installing npm dependencies..." -ForegroundColor Yellow
        Push-Location $FrontendPath
        npm install -q
        Pop-Location
    }
    
    $EnvLocalPath = Join-Path $FrontendPath ".env.local"
    if (-not (Test-Path $EnvLocalPath)) {
        Write-Host "📝 Creating frontend .env.local..." -ForegroundColor Yellow
        @"
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
"@ | Out-File -Encoding UTF8 -FilePath $EnvLocalPath
    }
    
    Write-Host "`nFrontend will be available at:" -ForegroundColor Cyan
    Write-Host "  - http://localhost:3000" -ForegroundColor Green
    Write-Host "`nMake sure the backend is running on http://127.0.0.1:8000" -ForegroundColor Yellow
    Write-Host "`nPress Ctrl+C to stop" -ForegroundColor Yellow
    
    Push-Location $FrontendPath
    npm run dev
    Pop-Location
}

function Clean-Environment {
    Write-Host "`n🧹 Cleaning up..." -ForegroundColor Yellow
    
    if (Test-Path $VenvPath) {
        Remove-Item -Recurse -Force $VenvPath
        Write-Host "✅ Virtual environment removed" -ForegroundColor Green
    }
    
    Write-Host "✅ Cleanup complete" -ForegroundColor Green
}

function Show-Status {
    Write-Host "`n📊 Current Status:" -ForegroundColor Cyan
    
    Write-Host "`n[Python Environment]" -ForegroundColor Yellow
    if (Test-Path $VenvPath) {
        Write-Host "✅ Virtual environment exists: $VenvPath"
    } else {
        Write-Host "❌ Virtual environment not found"
    }
    
    Write-Host "`n[Configuration]" -ForegroundColor Yellow
    if (Test-Path $EnvFile) {
        Write-Host "✅ .env file exists"
        $lines = @(Get-Content $EnvFile | Where-Object { $_ -match "^[A-Z]" }).Count
        Write-Host "   Lines: $lines"
    } else {
        Write-Host "❌ .env file not found"
    }
    
    Write-Host "`n[DeepSeek Configuration]" -ForegroundColor Yellow
    Write-Host "Key: $(if ($DeepSeekKey) { $DeepSeekKey.Substring(0, 10) + '...' } else { '❌ Not provided' })"
    Write-Host "Model: deepseek-chat"
    Write-Host "API: https://api.deepseek.com"
    
    Write-Host "`n[Services]" -ForegroundColor Yellow
    Write-Host "Backend API:     http://127.0.0.1:8000/docs"
    Write-Host "Streamlit UI:    http://localhost:8501"
    Write-Host "Next.js Frontend: http://localhost:3000"
}

# Main switch
switch ($Action.ToLower()) {
    "setup" { Setup-Environment }
    "run-api" { 
        if (-not (Test-Path $VenvPath)) {
            Write-Host "Virtual environment not found. Running setup first..." -ForegroundColor Yellow
            Setup-Environment
        }
        Run-API 
    }
    "run-streamlit" { 
        if (-not (Test-Path $VenvPath)) {
            Write-Host "Virtual environment not found. Running setup first..." -ForegroundColor Yellow
            Setup-Environment
        }
        Run-Streamlit 
    }
    "run-frontend" { Run-Frontend }
    "clean" { Clean-Environment }
    "status" { Show-Status }
    default {
        Write-Host "Available commands:" -ForegroundColor Cyan
        Write-Host "  setup            - Set up virtual environment and dependencies"
        Write-Host "  run-api          - Start FastAPI backend"
        Write-Host "  run-streamlit    - Start Streamlit UI"
        Write-Host "  run-frontend     - Start Next.js frontend"
        Write-Host "  clean            - Remove virtual environment"
        Write-Host "  status           - Show current setup status"
    }
}
