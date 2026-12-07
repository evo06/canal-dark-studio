"""Utilitários opcionais para modo híbrido OpenArt MCP (download, normalização, contact sheet e custos)."""
from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw


def download_file(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        dst.write_bytes(resp.read())


def normalize_sprite(
    path: Path,
    canvas_w: int = 896,
    canvas_h: int = 1152,
    margin_x: int = 34,
    bottom_pad: int = 24,
    top_pad: int = 44,
) -> None:
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox()
    if not bbox:
        raise ValueError(f"Empty transparent sprite: {path}")
    cropped = im.crop(bbox)
    cw, ch = cropped.size
    max_w = canvas_w - 2 * margin_x
    max_h = canvas_h - top_pad - bottom_pad
    scale = min(max_w / cw, max_h / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    px = (canvas_w - nw) // 2
    py = canvas_h - bottom_pad - nh
    canvas.paste(resized, (px, py), resized)
    canvas.save(path, "PNG")


def build_contact_sheet(assets_dir: Path, cols: int = 6) -> Path:
    files = sorted(
        [
            p
            for p in assets_dir.iterdir()
            if p.suffix.lower() in (".png", ".jpg", ".jpeg") and p.name != "contact_sheet.jpg"
        ]
    )
    tw, th = 260, 260
    rows = max(1, (len(files) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * tw, rows * (th + 26)), (26, 36, 54))
    draw = ImageDraw.Draw(sheet)
    for idx, p in enumerate(files):
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, r * (th + 26)
        im = Image.open(p)
        if im.mode == "RGBA":
            bg = Image.new("RGB", im.size, (38, 56, 84))
            bg.paste(im, (0, 0), im)
            im = bg
        else:
            im = im.convert("RGB")
        im.thumbnail((tw - 12, th - 12), Image.Resampling.LANCZOS)
        ix = x0 + (tw - im.width) // 2
        iy = y0 + (th - im.height) // 2
        sheet.paste(im, (ix, iy))
        draw.text((x0 + 8, y0 + th + 4), p.name[:34], fill=(245, 224, 96))
    out = assets_dir / "contact_sheet.jpg"
    sheet.save(out, quality=90)
    print(f"Contact sheet saved: {out} ({len(files)} assets)")
    return out


def process_manifest(assets_dir: Path, items: list[dict[str, Any]]) -> None:
    assets_dir.mkdir(parents=True, exist_ok=True)
    for it in items:
        dst = assets_dir / it["name"]
        download_file(it["url"], dst)
        if it.get("sprite", False):
            normalize_sprite(dst)
        print(f"Processed {dst.name}")
    build_contact_sheet(assets_dir)


def write_cost_report(
    video_dir: Path,
    entries: list[dict[str, Any]],
    balance_before: float,
    balance_after: float,
    *,
    project: str = "Personal Project",
    folder: str = "",
) -> Path:
    """Grava COSTS.md padronizado com consumo de créditos OpenArt/MCP."""
    total_spent = sum(float(e.get("total_credits", 0)) for e in entries)
    lines = [
        f"# Relatório de Custos MCP/OpenArt — {video_dir.name}",
        "",
        f"- **Projeto:** `{project}`",
        f"- **Pasta:** `{folder or video_dir.name}`",
        f"- **Saldo inicial:** `{balance_before}` créditos",
        f"- **Total gasto neste vídeo:** `{total_spent}` créditos",
        f"- **Saldo final:** `{balance_after}` créditos",
        "",
        "| Lote / Descrição | Modelo | Qtd | Unitário | Total |",
        "|---|---|---:|---:|---:|",
    ]
    for e in entries:
        lines.append(
            f"| {e.get('label', '')} | `{e.get('model', '')}` | {e.get('qty', 1)} | {e.get('unit_credits', 0)} | {e.get('total_credits', 0)} |"
        )
    out = video_dir / "COSTS.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
