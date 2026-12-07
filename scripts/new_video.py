#!/usr/bin/env python3
"""Gera o scaffold completo de um novo vídeo conectado ao canal e estilo ativos."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.config_loader import load_effective_config


def slugify(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-") or "video"


def build_index_html(eff: dict, title: str) -> str:
    style_id = eff["_style_id"]
    res = eff.get("resolution", [1080, 1920])
    w, h = int(res[0]), int(res[1])
    handle = eff.get("channel", {}).get("handle", "@Canal")
    bg_hex = eff.get("palette", {}).get("bg_hex", "#144bb4")
    cap = eff.get("caption", {})
    cap_top = int(round(h * (float(cap.get("position_y_pct", 71.6)) / 100.0)))
    cap_size = int(cap.get("font_size_px", 72))
    cap_color = cap.get("color", "#fcf9f5")
    cap_stroke = cap.get("stroke_color", "#060501")
    cap_font = cap.get("font_family", '"Poppins", Arial, sans-serif')

    tpl_path = ROOT / "styles" / style_id / "scene_template" / "index.html"
    if tpl_path.is_file():
        html = tpl_path.read_text(encoding="utf-8")
    else:
        html = (ROOT / "styles" / "01-palito-3d" / "scene_template" / "index.html").read_text(encoding="utf-8")

    repl = {
        "{{VIDEO_TITLE}}": title,
        "{{WIDTH}}": str(w),
        "{{HEIGHT}}": str(h),
        "{{BG_HEX}}": bg_hex,
        "{{CHANNEL_HANDLE}}": handle,
        "{{CAPTION_TOP_PX}}": str(cap_top),
        "{{CAPTION_FONT}}": cap_font,
        "{{CAPTION_SIZE_PX}}": str(cap_size),
        "{{CAPTION_COLOR}}": cap_color,
        "{{CAPTION_STROKE}}": cap_stroke,
    }
    for k, v in repl.items():
        html = html.replace(k, v)
    return html


def build_starter_app_js(eff: dict) -> str:
    style_id = eff["_style_id"]
    res = eff.get("resolution", [1080, 1920])
    w, h = int(res[0]), int(res[1])
    bg_hex = eff.get("palette", {}).get("bg_hex", "#144bb4")
    accent_hex = eff.get("palette", {}).get("accent_hex", "#d8364b")

    if style_id == "01-palito-3d":
        return f"""import * as THREE from 'three';
import {{ createStageSystem }} from '/styles/01-palito-3d/palito_core.js';

async function init() {{
  const timings = await (await fetch('../audio/naracao_timings.json')).json();
  const stage = createStageSystem({{ bgColor: '{bg_hex}' }});
  const cube = new THREE.Mesh(
    new THREE.BoxGeometry(1.4, 1.4, 1.4),
    new THREE.MeshStandardMaterial({{ color: '{accent_hex}', roughness: 0.45 }})
  );
  cube.position.y = 0.7;
  cube.castShadow = true;
  stage.scene.add(cube);
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(30, 30),
    new THREE.MeshStandardMaterial({{ color: 0x2a364c, roughness: 0.9 }})
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  stage.scene.add(floor);

  window.renderAtTime = (t) => {{
    cube.rotation.y = t * 1.1;
    stage.setCam([Math.sin(t * 0.4) * 3.8, 2.2, 5.2], [0, 0.7, 0], 45);
    stage.renderPost({{ time: t }});
    stage.updateCaption(timings.captions || [], t);
  }};
  window.renderAtTime(0);
  window.__ready = true;
}}

init().catch((err) => {{ console.error(err); window.__initError = String(err); }});
"""

    if style_id == "06-doc-3d-escuro":
        handle = eff.get("channel", {}).get("handle", "@Canal")
        return f"""import * as THREE from 'three';
import {{ createOverlayDOM }} from '/styles/06-doc-3d-escuro/overlays.js';

async function init() {{
  const canvas = document.getElementById('gl-canvas');
  const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, preserveDrawingBuffer: true }});
  renderer.setSize({w}, {h}, false);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('{bg_hex}');
  const camera = new THREE.PerspectiveCamera(42, {w} / {h}, 0.1, 100);
  scene.add(new THREE.AmbientLight(0x8899aa, 0.4));
  const key = new THREE.DirectionalLight('{accent_hex}', 2.0);
  key.position.set(4, 7, 5);
  scene.add(key);

  const box = new THREE.Mesh(
    new THREE.BoxGeometry(1.5, 1.5, 1.5),
    new THREE.MeshStandardMaterial({{ color: 0xc9ccd0, roughness: 0.6 }})
  );
  scene.add(box);
  createOverlayDOM('{handle}');

  window.renderAtTime = (t) => {{
    box.rotation.y = t * 0.6;
    camera.position.set(0, 1.8, 5.0);
    camera.lookAt(0, 0, 0);
    renderer.render(scene, camera);
  }};
  window.renderAtTime(0);
  window.__ready = true;
}}

init().catch((err) => {{ console.error(err); window.__initError = String(err); }});
"""

    return f"""import * as THREE from 'three';

async function init() {{
  const timings = await (await fetch('../audio/naracao_timings.json')).json();
  const canvas = document.getElementById('gl-canvas');
  const captionEl = document.getElementById('caption-text');
  const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, preserveDrawingBuffer: true }});
  renderer.setSize({w}, {h}, false);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('{bg_hex}');
  const camera = new THREE.PerspectiveCamera(45, {w} / {h}, 0.1, 120);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 1.1));
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(1.4, 1.4, 1.4),
    new THREE.MeshStandardMaterial({{ color: '{accent_hex}', roughness: 0.4 }})
  );
  scene.add(mesh);

  window.renderAtTime = (t) => {{
    mesh.rotation.y = t * 0.9;
    camera.position.set(0, 1.4, 5.0);
    camera.lookAt(0, 0, 0);
    renderer.render(scene, camera);
    if (captionEl) {{
      const cue = (timings.captions || []).find((c) => t >= c.start && t < c.end);
      captionEl.textContent = cue ? cue.text : '';
    }}
  }};
  window.renderAtTime(0);
  window.__ready = true;
}}

init().catch((err) => {{ console.error(err); window.__initError = String(err); }});
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Cria pasta completa de um novo vídeo conectado ao core/.")
    ap.add_argument("--number", type=int, required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--demo", action="store_true", help="Gera roteiro curto de calibração (15-20s)")
    args = ap.parse_args()

    eff = load_effective_config(repo_root=ROOT)
    ch = eff.get("channel", {})
    handle = ch.get("handle", "@Canal")
    channel_slug = ch.get("slug", "canal")
    clean_slug = slugify(args.slug)
    folder_name = f"{args.number:02d}-{clean_slug}"
    mp4_name = f"{channel_slug}-{args.number:02d}-{clean_slug}.mp4"

    vdir = ROOT / "videos" / folder_name
    (vdir / "scene").mkdir(parents=True, exist_ok=True)
    (vdir / "audio").mkdir(parents=True, exist_ok=True)

    video_json = {
        "number": args.number,
        "slug": clean_slug,
        "title": args.title,
        "style_id": eff["_style_id"],
        "mp4_name": mp4_name,
        "is_demo": bool(args.demo),
    }
    (vdir / "video.json").write_text(json.dumps(video_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    beats = (
        [
            {"id": 1, "name": "hook", "pause_after": 0.10, "duration": 4.5, "tts": "Esta cena rápida testa câmera, cores, ritmo e legenda do novo canal."},
            {"id": 2, "name": "detail", "pause_after": 0.12, "duration": 6.0, "tts": "Se a voz, a sombra e o corte estiverem nítidos no celular, podemos escalar para o vídeo completo."},
            {"id": 3, "name": "outro", "pause_after": 0.80, "duration": 5.5, "tts": "Calibração concluída com sucesso."},
        ]
        if args.demo
        else [
            {"id": 1, "name": "hook", "pause_after": 0.10, "duration": 3.5, "tts": "Substitua este gancho por uma abertura imediata em até dois segundos."},
            {"id": 2, "name": "context", "pause_after": 0.12, "duration": 8.0, "tts": "Desenvolva a explicação principal com fatos conferidos e ritmo ágil."},
            {"id": 3, "name": "outro", "pause_after": 1.00, "duration": 5.0, "tts": "Feche com uma virada memorável ligada ao gancho inicial."},
        ]
    )

    (vdir / "build_audio.py").write_text(
        f"""#!/usr/bin/env python3
from __future__ import annotations
import argparse, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from core.audio_core import run_audio_build

BEATS = {json.dumps(beats, ensure_ascii=False, indent=4)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mix-only", action="store_true")
    args = ap.parse_args()
    run_audio_build(ROOT, BEATS, seed={100 + args.number}, mix_only=args.mix_only)
""",
        encoding="utf-8",
    )

    (vdir / "render.py").write_text(
        f"""#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent))
from core.render_core import run_cli

if __name__ == "__main__":
    run_cli(ROOT, "{mp4_name}")
""",
        encoding="utf-8",
    )

    (vdir / "make_cover.py").write_text(
        f"""#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent))
from core.cover_srt_core import generate_srt_and_covers

CFG = {{
    "pill": "{eff.get('channel', {}).get('niche', 'CURIOSIDADE').upper()}",
    "hl_white": "{args.title.upper()[:24]}",
    "hl_gold": "EM DETALHES",
    "fact_accent": "EP. #{args.number:02d}",
    "fact_rest": "{handle}",
    "fact_sub": "ESTILO {eff['_style_id'].upper()}",
}}

if __name__ == "__main__":
    generate_srt_and_covers(ROOT, CFG)
""",
        encoding="utf-8",
    )

    (vdir / "qa.py").write_text(
        f"""#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent))
from core.qa_core import run_qa

if __name__ == "__main__":
    rep = run_qa(ROOT, "{mp4_name}")
    raise SystemExit(0 if rep["passed"] else 1)
""",
        encoding="utf-8",
    )

    (vdir / "scene" / "index.html").write_text(build_index_html(eff, args.title), encoding="utf-8")
    (vdir / "scene" / "app.js").write_text(build_starter_app_js(eff), encoding="utf-8")

    (vdir / "ROTEIRO.md").write_text(
        f"# Roteiro — {args.title}\n\n- **Canal:** {ch.get('name', 'Canal')} (`{handle}`)\n- **Estilo:** `{eff['_style_id']}`\n- **Tipo:** {'Demo de calibração (15-20s)' if args.demo else 'Episódio completo'}\n\n## Falas / Beats\n"
        + "\n".join(f"- **Beat {b['id']} ({b['name']}):** {b['tts']}" for b in beats)
        + "\n",
        encoding="utf-8",
    )
    (vdir / "PUBLICACAO.md").write_text(
        f"# Publicação — {args.title}\n\n## Opções de Título\n1. {args.title}\n2. ...\n3. ...\n\n## Legenda / Descrição\n(Revisar com a skill `humanizer` antes de publicar.)\n\n## Fontes\n- ...\n",
        encoding="utf-8",
    )

    print(f"Video scaffold created: {vdir} (style={eff['_style_id']}, demo={args.demo})")


if __name__ == "__main__":
    main()
