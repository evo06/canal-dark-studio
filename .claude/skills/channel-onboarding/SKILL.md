---
name: channel-onboarding
description: >
  Assistente interativo de primeira execução para configurar um novo canal neste estúdio:
  define identidade do canal, escolhe entre os 7 estilos prontos ou cria um estilo novo
  a partir de um link de canal/vídeo de referência (usando yt-dlp, watch e rea-video),
  configura ferramentas (100% código gratuito vs. MCPs/APIs externas) e prepara uma demo
  curta de calibração. Dispare sempre que channel.json não existir na raiz ou quando o
  usuário pedir para criar, configurar ou clonar um estilo de canal.
---

# Channel Onboarding — Assistente de Configuração do Estúdio

Conduza este fluxo de forma clara, objetiva e em português (ou no idioma do usuário). Não pule etapas e não assuma valores de marca sem confirmar.

---

## Etapa 1 — Identidade do Canal
Pergunte ao usuário (em uma única mensagem organizada ou usando `ask_question` para múltiplas escolhas):
1. **Nome do canal** (ex.: `Atlas Oculto`, `Engenharia em Pixel`)
2. **`@handle`** (ex.: `@AtlasOculto`)
3. **Idioma principal e voz** (padrão `pt-BR`; se usar `edge-tts`, sugerir voz compatível como `pt-BR-AntonioNeural` ou `pt-BR-FranciscaNeural`)
4. **Nicho / tema central** (curiosidades históricas, engenharia, geografia, mistérios, finanças, etc.)
5. **Plataformas alvo** (`Shorts`, `TikTok`, `Reels`, `YouTube 16:9`)

---

## Etapa 2 — Escolha do Estilo Visual (7 Prontos OU Link de Referência)
Leia `styles/CATALOG.json` e apresente os **7 estilos disponíveis** mais a **Opção 8**:

| ID | Nome | Formato | FPS | Voz | Modo 100% Código |
|---|---|---|---|---|---|
| `01-palito-3d` | Palito 2D em cenário 3D | `1080×1920` | `30` | Sim | Total (procedural) ou Híbrido |
| `02-mapa-vox` | Documentário de mapa (Vox) | `1920×1080` | `30` | Sim | Total |
| `03-pixel-3d` | Explicativo 3D em pixel | `1080×1920` (`360×640×3`) | `30` | Não (instrumental) | Total |
| `04-blocos` | História de blocos | `1080×1920` | `30` | Sim | Total |
| `05-3d-realista` | Short 3D realista PBR | `1080×1920` | `30` | Sim | Total (CC0 Poly Haven / Quaternius) |
| `06-doc-3d-escuro` | Documentário 3D escuro (fern) | `1080×1920` | `25` | Sim | Total |
| `07-cinema-2d` | História 2D de cinema (Zelva) | `1080×1920` | `24` | Sim | Parcial (block-out 2D em código; acabamento pede gerador) |
| **Opção 8** | **Criar estilo novo a partir de canal/vídeo de referência** | Medido | Medido | Medido | Definido após análise |

### Se o usuário escolher a Opção 8 (Link de Canal ou Vídeo de Referência):
1. Peça o **link do canal** ou de **2 a 5 vídeos de referência** do estilo desejado.
2. Baixe amostras representativas (até 2–3 vídeos curtos ou os primeiros 60–90 s) para `references/<slug>/downloads/` usando `yt-dlp`:
   ```bash
   yt-dlp --playlist-items 1-3 -f "bv*[height<=1080]+ba/b[height<=1080]" -o "references/<slug>/downloads/%(id)s.%(ext)s" "<URL>"
   ```
3. Leia e aplique as skills **`watch`** e **`rea-video`** sobre os arquivos baixados (e `ffprobe` para confirmar resolução exata e FPS). Extraia métricas concretas:
   - Resolução (`width × height`) e `fps`
   - Duração média dos planos, movimentos de câmera e tipos de transição (corte seco, chicote, zoom, fusão)
   - Paleta hexadecimal medida (`bg_hex`, `accent_hex`, texto, sombra)
   - Tipografia e posição da legenda (altura em `%`, nº de palavras por bloco, caixa alta ou normal, ou ausência de legenda)
   - Áudio: se há narração ou apenas trilha, ritmo/BPM, timbre da voz e loudness aproximado (`LUFS`)
   - Estrutura de roteiro (como abre nos primeiros 3 s, pessoa verbal, ritmo de entrega)
4. Crie o novo estilo executando:
   ```bash
   python scripts/scaffold_custom_style.py --slug "<slug>" --name "<Nome>" --reference "<URL>" --width <W> --height <H> --fps <FPS> --requires-voice <true|false> --target-lufs <LUFS> --code-only-support <full|partial-blockout> --summary "<resumo>"
   ```
5. Preencha `styles/custom-<slug>/GUIDE.md` e `styles/custom-<slug>/style.json` com todas as métricas medidas e mostre o resumo ao usuário para confirmação.

---

## Etapa 3 — Ferramentas (100% Código vs. MCPs/APIs Externas)
Pergunte separadamente se o usuário quer usar alguma ferramenta paga/externa (MCP ou API) para:
1. **Imagens** (cenários, personagens, texturas)
2. **Vídeos** (clipes gerados por IA)
3. **Áudio / Voz** (dublagem neural paga, geração musical)

### Caso A — Respondeu "Não" para tudo (Modo `code-only` · Custo Zero)
- Configure `tools.mode = "code-only"`:
  - Imagens/Cenários: `code-threejs` (Three.js + Canvas 2D + texturas procedurais / assets CC0).
  - Vídeo: `code-playwright-threejs` (render determinístico quadro a quadro + FFmpeg).
  - Áudio: `code-edge-tts` (quando `requires_voice: true`) ou `code-procedural` (quando `requires_voice: false`), com BGM/SFX gerados em Python.
- **Aviso importante:** se o estilo escolhido tiver `code_only_support: "partial-blockout"` (como `07-cinema-2d`), explique claramente que o modo 100% código entrega o block-out 2D, movimentos de câmera, paralaxe e legendas, mas o acabamento ilustrado quadro a quadro exige gerador externo — pergunte se prefere conectar um MCP ou adaptar o estilo para 100% Three.js estilizado.

### Caso B — Respondeu "Sim" para algum item (Modo `hybrid-mcp`)
- Pergunte **qual ferramenta** ele vai usar em cada pilar (ex.: **OpenArt MCP** para imagens/vídeo, **ElevenLabs** para voz, etc.).
- Para **OpenArt MCP**: ao rodar `scripts/init_channel.py` com `--image-tool openart` ou `--video-tool openart`, o script gera `.mcp.json` a partir de `templates/mcp/openart.json`.
- Oriente o usuário a autenticar/habilitar o servidor MCP no Antigravity ou Claude Code (ver `templates/mcp/README.md`) e confirme a conexão (ex.: `openart_account_get`) antes da primeira geração.
- Ative o registro obrigatório de consumo em `COSTS.md` por vídeo.

---

## Etapa 4 — Provisionamento e Demo de Calibração
1. Execute `scripts/init_channel.py` com todas as escolhas validadas:
   ```bash
   python scripts/init_channel.py \
     --name "<Nome>" --handle "<@handle>" --style "<style_id>" \
     --lang "<idioma>" --niche "<nicho>" --platforms "<shorts,tiktok,youtube>" \
     --image-tool "<code|openart|custom>" --video-tool "<code|openart|custom>" \
     --audio-tool "<code-edge-tts|code-procedural|elevenlabs|custom>" \
     --voice "<voz>" --rate "<rate>" --pitch "<pitch>"
   ```
2. Confirme os arquivos criados (`channel.json`, `IDENTIDADE.md`, `BANCO-DE-ROTEIROS.md`, `.claude/rules/10-active-channel.md` e `.mcp.json` se aplicável).
3. Sugira criar uma **demo curta de 15–20 segundos** (`python scripts/new_video.py --number 1 --slug demo-calibracao --title "Demo de Calibração" --demo`) para validar visual, ritmo, áudio e legenda antes de escalar para vídeos completos.
