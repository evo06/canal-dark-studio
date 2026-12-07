# Instalador do Canal Dark Studio (Windows PowerShell 5.1+)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "=== Canal Dark Studio — Setup (Windows) ===" -ForegroundColor Cyan

# 1. Verificar binários obrigatórios
$missing = @()
foreach ($cmd in @("ffmpeg", "ffprobe", "node")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        $missing += $cmd
    }
}

$pyCmd = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    $pyCmd = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $pyCmd = "py"
} else {
    $missing += "python"
}

if ($missing.Count -gt 0) {
    Write-Host "ERRO: Ferramentas ausentes no PATH: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "Instale Python 3.11+, FFmpeg (com ffprobe) e Node.js antes de continuar." -ForegroundColor Yellow
    exit 1
}

# 2. Criar .venv (usa uv se disponível, senão python -m venv)
if (-not (Test-Path ".venv")) {
    Write-Host "Criando ambiente virtual .venv..." -ForegroundColor Yellow
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        uv venv .venv
    } else {
        & $pyCmd -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$VenvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPy)) {
    Write-Host "ERRO: .venv criada mas $VenvPy não foi encontrado." -ForegroundColor Red
    exit 1
}

# 3. Instalar dependências Python + Playwright Chromium
Write-Host "Instalando dependências Python..." -ForegroundColor Yellow
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv pip install --python $VenvPy -r requirements.txt
} else {
    & $VenvPy -m pip install --upgrade pip
    & $VenvPy -m pip install -r requirements.txt
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Instalando Chromium para Playwright..." -ForegroundColor Yellow
& $VenvPy -m playwright install chromium
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 4. Sincronizar .agents/skills -> .claude/skills como diretórios reais (sem junctions)
$AgentsSkills = Join-Path $Root ".agents\skills"
$ClaudeSkills = Join-Path $Root ".claude\skills"
if (Test-Path $AgentsSkills) {
    New-Item -ItemType Directory -Force -Path $ClaudeSkills | Out-Null
    foreach ($dir in Get-ChildItem $AgentsSkills -Directory) {
        $dst = Join-Path $ClaudeSkills $dir.Name
        if (-not (Test-Path $dst)) {
            Copy-Item -Recurse -Force $dir.FullName $dst
        }
    }
}

# 5. Verificar Three.js local
$ThreeModule = Join-Path $Root "vendor\three.js\build\three.module.js"
if (-not (Test-Path $ThreeModule)) {
    Write-Host "AVISO: vendor/three.js/build/three.module.js não encontrado." -ForegroundColor Yellow
    Write-Host "Clone ou baixe Three.js para vendor/three.js antes de renderizar cenas 3D." -ForegroundColor Yellow
} else {
    Write-Host "Three.js local verificado." -ForegroundColor Green
}

Write-Host ""
Write-Host "Pronto! Ambiente configurado em $Root" -ForegroundColor Green
Write-Host "Abra esta pasta no Antigravity ou Claude Code e digite: Quero configurar meu canal." -ForegroundColor Cyan
