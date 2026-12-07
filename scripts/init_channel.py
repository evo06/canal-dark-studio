#!/usr/bin/env python3
"""Inicializa channel.json, IDENTIDADE.md, regra ativa e .mcp.json opcional."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "meu-canal"


def main() -> None:
    ap = argparse.ArgumentParser(description="Inicializa a configuração do canal no estúdio.")
    ap.add_argument("--name", required=True)
    ap.add_argument("--handle", required=True)
    ap.add_argument("--style", required=True)
    ap.add_argument("--lang", default="pt-BR")
    ap.add_argument("--niche", default="Curiosidades")
    ap.add_argument("--platforms", default="shorts,tiktok,youtube")
    ap.add_argument("--image-tool", default="code", choices=["code", "openart", "custom"])
    ap.add_argument("--video-tool", default="code", choices=["code", "openart", "custom"])
    ap.add_argument("--audio-tool", default="code-edge-tts", choices=["code-edge-tts", "code-procedural", "elevenlabs", "custom"])
    ap.add_argument("--voice", default="pt-BR-AntonioNeural")
    ap.add_argument("--rate", default="+18%")
    ap.add_argument("--pitch", default="-2Hz")
    ap.add_argument("--bg-hex", default=None)
    ap.add_argument("--accent-hex", default=None)
    ap.add_argument("--openart-project", default="Personal Project")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    catalog = json.loads((ROOT / "styles" / "CATALOG.json").read_text(encoding="utf-8"))
    valid_ids = {s["id"] for s in catalog.get("styles", [])}
    if args.style not in valid_ids:
        raise SystemExit(f"Estilo '{args.style}' não encontrado em styles/CATALOG.json. Disponíveis: {sorted(valid_ids)}")

    channel_json_path = ROOT / "channel.json"
    if channel_json_path.exists() and not args.force:
        raise SystemExit("channel.json já existe. Use --force para sobrescrever.")

    style_cfg = json.loads((ROOT / "styles" / args.style / "style.json").read_text(encoding="utf-8"))
    palette = style_cfg.get("palette", {})
    bg_hex = args.bg_hex or palette.get("bg_hex", "#144bb4")
    accent_hex = args.accent_hex or palette.get("accent_hex", "#d8364b")

    handle = args.handle if args.handle.startswith("@") else f"@{args.handle}"
    slug = slugify(args.name)
    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]

    uses_external = (
        args.image_tool != "code"
        or args.video_tool != "code"
        or args.audio_tool not in ("code-edge-tts", "code-procedural")
    )
    tools_mode = "hybrid-mcp" if uses_external else "code-only"

    mcp_servers: list[str] = []
    if args.image_tool == "openart" or args.video_tool == "openart":
        mcp_servers.append("openart")

    repl = {
        "{{CHANNEL_NAME}}": args.name,
        "{{CHANNEL_HANDLE}}": handle,
        "{{CHANNEL_SLUG}}": slug,
        "{{LANGUAGE}}": args.lang,
        "{{NICHE}}": args.niche,
        "{{PLATFORMS_JSON}}": json.dumps(platforms),
        "{{PLATFORMS_STR}}": ", ".join(platforms),
        "{{STYLE_ID}}": args.style,
        "{{TOOLS_MODE}}": tools_mode,
        "{{IMAGE_TOOL}}": args.image_tool,
        "{{VIDEO_TOOL}}": args.video_tool,
        "{{AUDIO_TOOL}}": args.audio_tool,
        "{{VOICE_NAME}}": args.voice,
        "{{VOICE_RATE}}": args.rate,
        "{{VOICE_PITCH}}": args.pitch,
        "{{BG_HEX}}": bg_hex,
        "{{ACCENT_HEX}}": accent_hex,
        "{{MCP_SERVERS_JSON}}": json.dumps(mcp_servers),
        "{{OPENART_PROJECT}}": args.openart_project,
    }

    tpl_dir = ROOT / "templates" / "channel"

    def render_tpl(src_name: str, dst_path: Path) -> None:
        txt = (tpl_dir / src_name).read_text(encoding="utf-8")
        for k, v in repl.items():
            txt = txt.replace(k, v)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        dst_path.write_text(txt, encoding="utf-8")

    render_tpl("channel.template.json", channel_json_path)
    render_tpl("IDENTIDADE.template.md", ROOT / "IDENTIDADE.md")
    render_tpl("BANCO-DE-ROTEIROS.template.md", ROOT / "BANCO-DE-ROTEIROS.md")
    render_tpl("active-channel.rule.template.md", ROOT / ".claude" / "rules" / "10-active-channel.md")
    (ROOT / "videos").mkdir(exist_ok=True)

    # Configura .mcp.json somente quando OpenArt for escolhido
    if "openart" in mcp_servers:
        mcp_dst = ROOT / ".mcp.json"
        openart_tpl = json.loads((ROOT / "templates" / "mcp" / "openart.json").read_text(encoding="utf-8"))
        if mcp_dst.is_file():
            cur = json.loads(mcp_dst.read_text(encoding="utf-8"))
            cur.setdefault("mcpServers", {}).update(openart_tpl["mcpServers"])
            mcp_dst.write_text(json.dumps(cur, indent=2) + "\n", encoding="utf-8")
        else:
            mcp_dst.write_text(json.dumps(openart_tpl, indent=2) + "\n", encoding="utf-8")
        print(f"MCP configured: {mcp_dst}")

    print(f"Channel initialized: {args.name} ({handle}) · style={args.style} · mode={tools_mode}")


if __name__ == "__main__":
    main()
