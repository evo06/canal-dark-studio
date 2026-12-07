---
description: Roteador universal multi-canal do estúdio — dispara onboarding se channel.json não existir e aplica o estilo ativo + gates de QA.
---

# Roteador Universal de Produção

## 1. Verificação Inicial (Onboarding)
- Verifique se `channel.json` existe na raiz do projeto.
- **Se NÃO existir:** pare qualquer geração de vídeo e execute a skill `channel-onboarding` ([`.claude/skills/channel-onboarding/SKILL.md`](../skills/channel-onboarding/SKILL.md)) conduzindo as perguntas em português ao usuário (nome do canal, estilo entre os 7 disponíveis ou link de referência, ferramentas 100% código vs. MCP).

## 2. Contexto do Canal Ativo
- Com `channel.json` presente, leia `channel.json`, `IDENTIDADE.md`, `styles/<style_id>/style.json` e `styles/<style_id>/GUIDE.md`.
- Toda configuração técnica (resolução, fps, posição/estilo de legenda, target LUFS, uso ou não de voz) vem de `styles/<style_id>/style.json` mesclado com `channel.json` via `core/config_loader.py`.

## 3. Gates Obrigatórios
- Aplicar `humanizer` em todo texto autoral (`ROTEIRO.md`, `build_audio.py`, `PUBLICACAO.md`).
- Validar `--preview` (`Determinism f137 OK: True` + inspeção visual de `preview_sheet.jpg`).
- Validar render final com `qa.py` (`core/qa_core.py`: `ffprobe`, `flash_check.py`, `ebur128`, `final_qa_sheet.jpg`).
- Gerar `PUBLICACAO.md`, `legendas.srt` (se `requires_voice`), capas das plataformas ativas e `COSTS.md` (se `tools.mode != "code-only"`).
