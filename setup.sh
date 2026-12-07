#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "=== Canal Dark Studio — Setup (macOS / Linux) ==="

missing=()
for cmd in ffmpeg ffprobe node; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    missing+=("$cmd")
  fi
done

PY_CMD=""
if command -v python3 >/dev/null 2>&1; then
  PY_CMD="python3"
elif command -v python >/dev/null 2>&1; then
  PY_CMD="python"
else
  missing+=("python3")
fi

if [ ${#missing[@]} -gt 0 ]; then
  echo "ERRO: Ferramentas ausentes no PATH: ${missing[*]}"
  echo "Instale Python 3.11+, FFmpeg (com ffprobe) e Node.js antes de continuar."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "Criando ambiente virtual .venv..."
  if command -v uv >/dev/null 2>&1; then
    uv venv .venv
  else
    "$PY_CMD" -m venv .venv
  fi
fi

VENV_PY="$ROOT/.venv/bin/python"

echo "Instalando dependências Python..."
if command -v uv >/dev/null 2>&1; then
  uv pip install --python "$VENV_PY" -r requirements.txt
else
  "$VENV_PY" -m pip install --upgrade pip
  "$VENV_PY" -m pip install -r requirements.txt
fi

echo "Instalando Chromium para Playwright..."
"$VENV_PY" -m playwright install chromium

# Sincroniza .agents/skills -> .claude/skills como cópias reais
if [ -d "$ROOT/.agents/skills" ]; then
  mkdir -p "$ROOT/.claude/skills"
  for dir in "$ROOT/.agents/skills"/*/; do
    [ -d "$dir" ] || continue
    name="$(basename "$dir")"
    if [ ! -d "$ROOT/.claude/skills/$name" ]; then
      cp -R "${dir%/}" "$ROOT/.claude/skills/$name"
    fi
  done
fi

if [ ! -f "$ROOT/vendor/three.js/build/three.module.js" ]; then
  echo "AVISO: vendor/three.js/build/three.module.js não encontrado."
  echo "Baixe ou clone o Three.js em vendor/three.js antes de renderizar cenas 3D."
else
  echo "Three.js local verificado."
fi

echo ""
echo "Pronto! Ambiente configurado em $ROOT"
echo "Abra esta pasta no Antigravity ou Claude Code e digite: Quero configurar meu canal."
