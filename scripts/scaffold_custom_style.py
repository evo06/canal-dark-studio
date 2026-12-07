#!/usr/bin/env python3
"""Registra um novo estilo customizado a partir de análise de canal/vídeo de referência."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "custom-style"


def main() -> None:
    ap = argparse.ArgumentParser(description="Cria um novo estilo em styles/custom-<slug>/ e registra no CATALOG.json")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--requires-voice", default="true", choices=["true", "false"])
    ap.add_argument("--target-lufs", type=float, default=-15.0)
    ap.add_argument("--code-only-support", default="full", choices=["full", "partial-blockout"])
    ap.add_argument("--summary", default="Estilo customizado extraído por engenharia reversa de referência.")
    ap.add_argument("--bg-hex", default="#101828")
    ap.add_argument("--accent-hex", default="#F5C542")
    ap.add_argument("--caption-enabled", default="true", choices=["true", "false"])
    ap.add_argument("--caption-y-pct", type=float, default=75.0)
    ap.add_argument("--caption-size-px", type=int, default=68)
    ap.add_argument("--caption-font", default="\"Poppins\", \"Segoe UI\", Arial, sans-serif")
    ap.add_argument("--caption-uppercase", default="false", choices=["true", "false"])
    ap.add_argument("--bgm-mood", default="upbeat", choices=["upbeat", "dark"])
    ap.add_argument("--bpm", type=float, default=120.0)
    args = ap.parse_args()

    clean_slug = slugify(args.slug)
    style_id = clean_slug if clean_slug.startswith("custom-") else f"custom-{clean_slug}"
    style_dir = ROOT / "styles" / style_id
    style_dir.mkdir(parents=True, exist_ok=True)

    render_family = "threejs-code" if args.code_only_support == "full" else "hybrid-blockout-video-mcp"

    tpl_dir = ROOT / "styles" / "_custom_template"
    guide_tpl = (tpl_dir / "GUIDE.template.md").read_text(encoding="utf-8")
    style_tpl = (tpl_dir / "style.template.json").read_text(encoding="utf-8")

    repl = {
        "{{STYLE_ID}}": style_id,
        "{{STYLE_NAME}}": args.name,
        "{{REFERENCE_URL}}": args.reference,
        "{{SUMMARY}}": args.summary,
        "{{WIDTH}}": str(args.width),
        "{{HEIGHT}}": str(args.height),
        "{{FPS}}": str(args.fps),
        "{{RENDER_FAMILY}}": render_family,
        "{{CODE_ONLY_SUPPORT}}": args.code_only_support,
        "{{REQUIRES_VOICE}}": args.requires_voice,
        "{{TARGET_LUFS}}": str(args.target_lufs),
        "{{BG_HEX}}": args.bg_hex,
        "{{ACCENT_HEX}}": args.accent_hex,
        "{{CAPTION_ENABLED}}": args.caption_enabled,
        "{{CAPTION_Y_PCT}}": str(args.caption_y_pct),
        "{{CAPTION_SIZE_PX}}": str(args.caption_size_px),
        "{{CAPTION_FONT}}": args.caption_font,
        "{{CAPTION_FONT_JSON}}": json.dumps(args.caption_font),
        "{{CAPTION_UPPERCASE}}": args.caption_uppercase,
        "{{BGM_MOOD}}": args.bgm_mood,
        "{{BPM}}": str(args.bpm),
    }
    for k, v in repl.items():
        guide_tpl = guide_tpl.replace(k, v)
        style_tpl = style_tpl.replace(k, v)

    (style_dir / "GUIDE.md").write_text(guide_tpl, encoding="utf-8")
    (style_dir / "style.json").write_text(style_tpl, encoding="utf-8")

    catalog_path = ROOT / "styles" / "CATALOG.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    styles_list = [s for s in catalog.get("styles", []) if s.get("id") != style_id]
    styles_list.append(
        {
            "id": style_id,
            "name": args.name,
            "reference": args.reference,
            "resolution": [args.width, args.height],
            "fps": args.fps,
            "render_family": render_family,
            "requires_voice": args.requires_voice == "true",
            "code_only_support": args.code_only_support,
            "engine_status": "guide-ready",
            "summary": args.summary,
        }
    )
    catalog["styles"] = styles_list
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Custom style registered: {style_id} -> {style_dir}")


if __name__ == "__main__":
    main()
