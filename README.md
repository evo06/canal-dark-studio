# Canal Dark Studio — Fábrica Replicável de Canais

Starter kit multi-estilo e multi-plataforma para criar canais de curiosidades, explicadores e documentários curtos ou longos com **Three.js + Playwright + FFmpeg + Edge-TTS** — funcionando **100% em código (custo zero)** ou em **modo híbrido com ferramentas externas via MCP** (como OpenArt).

Ao abrir este repositório pela primeira vez sem um canal configurado (`channel.json`), o agente inicia automaticamente um **assistente guiado (onboarding)** que pergunta o nome do canal, apresenta os **7 estilos prontos** (ou analisa um **link de canal/vídeo de referência** para criar um estilo novo) e configura as ferramentas escolhidas.

---

## Instalação Rápida

### Pré-requisitos
- **Python 3.11+**
- **FFmpeg** e **FFprobe** no `PATH`
- **Node.js 18+**

### Windows (PowerShell)
```powershell
.\setup.ps1
```

### macOS / Linux
```bash
chmod +x setup.sh
./setup.sh
```

Depois de instalar, abra esta pasta no **Antigravity** ou **Claude Code** e envie:
> `Quero configurar meu canal.`

---

## Como Funciona o Onboarding Automático

1. **Identidade do Canal:** nome, `@handle`, idioma, nicho e plataformas alvo (`Shorts`, `TikTok`, `Reels`, `YouTube 16:9`).
2. **Escolha do Estilo Visual (`styles/CATALOG.json`):**
   - `01-palito-3d` — Boneco palito 2D em cenário 3D (`1080×1920`, `30fps`)
   - `02-mapa-vox` — Documentário de mapa estilo papel de arquivo (`1920×1080`, `30fps`)
   - `03-pixel-3d` — Explicativo 3D pixelado sincronizado por BPM (`360×640 → 3×`, `30fps`, sem voz)
   - `04-blocos` — História de blocos em cidade 3D (`1080×1920`, `30fps`)
   - `05-3d-realista` — Short 3D realista PBR com CC0 (`1080×1920`, `30fps`)
   - `06-doc-3d-escuro` — Documentário 3D escuro com manequins e mapas (`1080×1920`, `25fps`)
   - `07-cinema-2d` — História 2D cinematográfica híbrida (`1080×1920`, `24fps`)
   - **Opção 8 — Estilo novo por link de referência:** você envia a URL de um canal ou 2–5 vídeos; o agente baixa amostras com `yt-dlp`, roda engenharia reversa (`watch` + `rea-video`) e gera `styles/custom-<slug>/GUIDE.md` + `style.json`.
3. **Ferramentas (Código vs. MCP):**
   - **100% Código:** Three.js procedural + Playwright + FFmpeg + `edge-tts` + músicas/SFX sintéticos.
   - **Híbrido (MCP/APIs):** conecta `.mcp.json` sob demanda (ex.: OpenArt MCP para imagens/vídeos) e registra custos por vídeo em `COSTS.md`.
4. **Demo de Calibração (15–20s):** gera um trecho curto antes do primeiro vídeo completo para aprovar câmera, cores, voz e legendas.

---

## Estrutura do Projeto

```text
canal-dark-studio/
├── AGENTS.md                 # Regras universais (dispara onboarding se não houver channel.json)
├── setup.ps1 / setup.sh      # Instaladores para Windows, macOS e Linux
├── requirements.txt          # Dependências Python
├── core/                     # Motor unificado (render, áudio, capas/SRT, QA, OpenArt)
├── styles/                   # Catálogo com os 7 estilos + _custom_template/
├── templates/                # Moldes de channel.json, IDENTIDADE.md e .mcp.json
├── scripts/                  # CLI: init_channel.py, new_video.py, scaffold_custom_style.py
├── .agents/skills/           # Skills de vídeo, 3D, design, humanização e onboarding
└── .claude/                  # Regras e espelho de skills para Claude Code
```

---

## Comandos Úteis (CLI)

```powershell
# Inicializar um canal manualmente (também feito pelo agente no onboarding)
.\.venv\Scripts\python.exe scripts\init_channel.py --name "Meu Canal" --handle "@MeuCanal" --style 01-palito-3d

# Criar scaffold de um novo vídeo (ou --demo para teste de 15-20s)
.\.venv\Scripts\python.exe scripts\new_video.py --number 1 --slug meu-tema --title "Meu Tema" --demo

# Gerar áudio, preview de frames, render MP4, capas/SRT e QA
.\.venv\Scripts\python.exe videos\01-meu-tema\build_audio.py
.\.venv\Scripts\python.exe videos\01-meu-tema\render.py --preview
.\.venv\Scripts\python.exe videos\01-meu-tema\render.py --render --workers 2
.\.venv\Scripts\python.exe videos\01-meu-tema\make_cover.py
.\.venv\Scripts\python.exe videos\01-meu-tema\qa.py
```
