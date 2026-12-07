# Canal Dark Studio — Protocolo Universal Multi-Canal e Multi-Estilo

Este repositório é um estúdio replicável para criar canais de vídeo com **Three.js + Playwright + FFmpeg + Edge-TTS** (100% código) ou **modo híbrido com MCPs/APIs externas**. Nenhum canal ou estilo vem travado por padrão.

## 1. Regra de Primeira Execução (Onboarding Obrigatório)
- Antes de criar roteiros ou gerar qualquer vídeo, verifique se **`channel.json`** existe na raiz do repositório.
- **Se `channel.json` NÃO existir:** carregue e execute imediatamente a skill [`channel-onboarding`](.agents/skills/channel-onboarding/SKILL.md) (também em [`.claude/skills/channel-onboarding/SKILL.md`](.claude/skills/channel-onboarding/SKILL.md)) para configurar:
  1. Identidade do canal (nome, `@handle`, idioma, nicho e plataformas).
  2. Estilo visual: escolher entre os **7 estilos prontos** em [`styles/CATALOG.json`](styles/CATALOG.json) **ou** enviar um **link de canal/vídeo de referência** para engenharia reversa automática (`watch` + `rea-video`) e geração de um novo guia em `styles/custom-<slug>/`.
  3. Stack de ferramentas (**100% código** vs. conexão de **MCPs/APIs externas** para imagem, vídeo e áudio).
  4. Demo de calibração curta (`15–20 s`) opcional antes do primeiro vídeo completo.

## 2. Regra de Canal Ativo
- Quando `channel.json` existir na raiz, carregue sempre:
  - [`channel.json`](channel.json) e [`IDENTIDADE.md`](IDENTIDADE.md)
  - `styles/<style_id>/style.json` e `styles/<style_id>/GUIDE.md`
  - `.claude/rules/10-active-channel.md` (se existir)
- Respeite `tools.mode` definido em `channel.json`:
  - `code-only`: proibido exigir APIs ou créditos pagos; use Three.js procedural, Canvas 2D, `edge-tts` (ou áudio procedural quando `requires_voice: false`) e render local determinístico.
  - `hybrid-mcp`: use as ferramentas configuradas em `.mcp.json` e registre obrigatoriamente os gastos por vídeo em `COSTS.md`.

## 3. Gates Obrigatórios de Qualidade (Todo Vídeo)
1. **Humanização de texto (`humanizer`):** revisar roteiro (`ROTEIRO.md`), falas (`build_audio.py`), títulos e descrições (`PUBLICACAO.md`) com a skill [`humanizer`](.agents/skills/humanizer/SKILL.md) preservando fatos, fontes e ritmo falado.
2. **Render determinístico (`window.renderAtTime(t)`):** validar `--preview` com `Determinism f137 OK: True` e inspecionar `preview_sheet.jpg`.
3. **QA automatizado (`core/qa_core.py`):** validar `ffprobe`, `flash_check.py` (`no flashes found`), loudness (`ebur128` alinhado ao `target_lufs` do estilo), `final_qa_sheet.jpg` e remoção de `tmp_*`.
4. **Entregáveis completos por episódio (`videos/<NN-slug>/`):**
   - MP4 final (`h264`/`aac`), `ROTEIRO.md`, `PUBLICACAO.md`, `legendas.srt` (quando houver fala), capas habilitadas em `channel.json` (`capa-shorts-1080x1920.jpg`, `capa-tiktok-1080x1920.jpg`, `capa-youtube-1280x720.jpg`) e `COSTS.md` (quando usar ferramentas pagas/MCP).
