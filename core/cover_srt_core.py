"""Pipeline compartilhado de SRT e capas multi-plataforma (modo OpenArt ou 100% código)."""
from __future__ import annotations

import functools
import http.server
import json
import threading
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from .config_loader import find_repo_root, load_effective_config


def fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(video_dir: Path) -> Path | None:
    timings_json = video_dir / "audio" / "naracao_timings.json"
    if not timings_json.is_file():
        return None
    meta = json.loads(timings_json.read_text(encoding="utf-8"))
    captions = meta.get("captions", [])
    if not captions:
        print("SRT skipped: style/video has 0 captions.")
        return None
    lines: list[str] = []
    for idx, cap in enumerate(captions, 1):
        lines.append(str(idx))
        lines.append(f"{fmt_srt_time(cap['start'])} --> {fmt_srt_time(cap['end'])}")
        lines.append(cap["text"])
        lines.append("")
    srt_out = video_dir / "legendas.srt"
    srt_out.write_text("\n".join(lines), encoding="utf-8")
    print(f"SRT saved: {srt_out} ({len(captions)} blocks)")
    return srt_out


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def start_server(root: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root))
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def _pick_code_hero_frame(video_dir: Path, base_url: str, cfg: dict[str, Any]) -> str:
    hero = cfg.get("hero_frame")
    if hero and (video_dir / hero).is_file():
        return f"{base_url}/{hero}"
    frames_dir = video_dir / "preview_frames"
    if frames_dir.is_dir():
        shots = sorted(frames_dir.glob("shot_*.jpg"))
        if shots:
            mid = shots[min(len(shots) - 1, max(0, len(shots) // 3))]
            return f"{base_url}/preview_frames/{mid.name}"
    return ""


def cover_html(video_dir: Path, base_url: str, kind: str, cfg: dict[str, Any], handle: str) -> str:
    w, h = (1080, 1920) if kind in ("shorts", "tiktok") else (1280, 720)
    bg_hex = cfg.get("bg_hex", "#144bb4")
    accent_hex = cfg.get("accent_hex", "#d8364b")
    font_family = cfg.get("font_family", '"Poppins", Arial, sans-serif')
    pill = cfg.get("pill", "")
    hl_white = cfg.get("hl_white", "CURIOSIDADE")
    hl_gold = cfg.get("hl_gold", "SURPREENDENTE")
    fact_accent = cfg.get("fact_accent", "")
    fact_rest = cfg.get("fact_rest", "")
    fact_sub = cfg.get("fact_sub", "")

    assets_dir = video_dir / "assets" / "openart"
    has_openart = bool(cfg.get("char_left")) and (assets_dir / str(cfg.get("char_left", ""))).is_file()

    if has_openart:
        assets_url = f"{base_url}/assets/openart"
        bg_sky = cfg["bg_sky"]
        bg_ground = cfg["bg_ground"]
        char_left = cfg["char_left"]
        char_right = cfg["char_right"]
        prop_mid = cfg["prop_mid"]
        prop_top = cfg["prop_top"]
        extra_imgs = (
            f'<div class="bg-sky" style="background-image:url(\'{assets_url}/{bg_sky}\')"></div>'
            + (f'<div class="bg-ground" style="background-image:url(\'{assets_url}/{bg_ground}\')"></div>' if kind != "youtube" else "")
            + '<div class="bg-vignette"></div>'
            + (f'<img class="prop-top" src="{assets_url}/{prop_top}" />' if prop_top else "")
            + f'<img class="char-left" src="{assets_url}/{char_left}" />'
            + (f'<img class="char-right" src="{assets_url}/{char_right}" />' if char_right else "")
            + (f'<img class="prop-mid" src="{assets_url}/{prop_mid}" />' if prop_mid else "")
        )
    else:
        hero_url = _pick_code_hero_frame(video_dir, base_url, cfg)
        bg_rule = f"background-image:url('{hero_url}');" if hero_url else f"background:{bg_hex};"
        extra_imgs = f'<div class="bg-sky" style="{bg_rule}"></div><div class="bg-vignette"></div>'

    fact_block = ""
    if fact_accent or fact_rest or fact_sub:
        fact_block = (
            f'<div class="fact-badge"><div class="fact-top"><span>{fact_accent}</span> {fact_rest}</div>'
            f'<div class="fact-sub">{fact_sub}</div></div>'
        )
    pill_block = f'<div class="top-pill">{pill}</div>' if pill else ""

    if kind == "shorts":
        return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: {w}px; height: {h}px; overflow: hidden; position: relative; font-family: {font_family}; background: {bg_hex}; }}
  .bg-sky {{ position: absolute; inset: 0; background-position: center; background-size: cover; filter: saturate(1.12) contrast(1.06); }}
  .bg-ground {{ position: absolute; left: 0; right: 0; bottom: 0; height: 470px; background-position: center; background-size: cover; border-top: 10px solid #060501; }}
  .bg-vignette {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,18,36,0.72) 0%, rgba(10,18,36,0.14) 38%, rgba(8,10,18,0.82) 100%); }}
  .prop-top {{ position: absolute; left: 50%; top: 555px; transform: translateX(-50%) rotate(-3deg); height: 320px; filter: drop-shadow(0 18px 20px rgba(0,0,0,0.52)); }}
  .watermark {{ position: absolute; top: 64px; right: 54px; padding: 10px 22px; border-radius: 999px; background: rgba(6,5,1,0.58); border: 2px solid rgba(252,249,245,0.65); color: #fcf9f5; font-size: 24px; font-weight: 800; }}
  .top-pill {{ position: absolute; top: 170px; left: 50%; transform: translateX(-50%); background: {accent_hex}; color: #fcf9f5; border: 7px solid #060501; border-radius: 999px; padding: 12px 38px; font-size: 34px; font-weight: 900; box-shadow: 0 10px 0 #060501; white-space: nowrap; }}
  .headline {{ position: absolute; top: 276px; left: 32px; right: 32px; text-align: center; line-height: 0.96; }}
  .hl-white {{ display: block; font-size: 98px; font-weight: 900; color: #fcf9f5; -webkit-text-stroke: 18px #060501; paint-order: stroke fill; filter: drop-shadow(0 10px 0 #060501); }}
  .hl-gold {{ display: block; font-size: 104px; font-weight: 900; color: #ffe033; -webkit-text-stroke: 18px #060501; paint-order: stroke fill; filter: drop-shadow(0 10px 0 #060501); margin-top: 6px; }}
  .char-left {{ position: absolute; left: -10px; bottom: 330px; height: 800px; filter: drop-shadow(0 18px 18px rgba(0,0,0,0.52)); transform: rotate(-3deg); }}
  .char-right {{ position: absolute; right: -12px; bottom: 340px; height: 790px; filter: drop-shadow(0 18px 18px rgba(0,0,0,0.52)); transform: rotate(3deg); }}
  .prop-mid {{ position: absolute; left: 50%; bottom: 315px; transform: translateX(-50%); height: 460px; filter: drop-shadow(0 16px 16px rgba(0,0,0,0.55)); }}
  .fact-badge {{ position: absolute; left: 50%; bottom: 128px; transform: translateX(-50%); background: #fcf9f5; border: 10px solid #060501; border-radius: 34px; padding: 18px 44px; text-align: center; box-shadow: 0 14px 0 #060501; white-space: nowrap; }}
  .fact-top {{ font-size: 58px; font-weight: 900; color: #060501; line-height: 1.0; }}
  .fact-top span {{ color: {accent_hex}; }}
  .fact-sub {{ font-size: 26px; font-weight: 800; color: #1c2544; margin-top: 6px; }}
</style></head><body>
  {extra_imgs}
  <div class="watermark">{handle}</div>
  {pill_block}
  <div class="headline"><span class="hl-white">{hl_white}</span><span class="hl-gold">{hl_gold}</span></div>
  {fact_block}
</body></html>"""

    if kind == "tiktok":
        return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: {w}px; height: {h}px; overflow: hidden; position: relative; font-family: {font_family}; background: {bg_hex}; }}
  .bg-sky {{ position: absolute; inset: 0; background-position: center; background-size: cover; filter: saturate(1.14) contrast(1.06); }}
  .bg-ground {{ position: absolute; left: 0; right: 0; bottom: 0; height: 520px; background-position: center; background-size: cover; border-top: 10px solid #060501; }}
  .bg-vignette {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,16,38,0.74) 0%, rgba(10,16,38,0.14) 36%, rgba(8,10,18,0.86) 100%); }}
  .watermark {{ position: absolute; top: 258px; left: 58px; padding: 8px 20px; border-radius: 999px; background: rgba(6,5,1,0.64); border: 2px solid rgba(252,249,245,0.68); color: #fcf9f5; font-size: 22px; font-weight: 800; }}
  .top-pill {{ position: absolute; top: 326px; left: 58px; background: {accent_hex}; color: #fcf9f5; border: 7px solid #060501; border-radius: 999px; padding: 10px 30px; font-size: 28px; font-weight: 900; box-shadow: 0 9px 0 #060501; white-space: nowrap; }}
  .headline {{ position: absolute; top: 412px; left: 54px; right: 135px; text-align: left; line-height: 0.94; }}
  .hl-white {{ display: block; font-size: 88px; font-weight: 900; color: #fcf9f5; -webkit-text-stroke: 18px #060501; paint-order: stroke fill; filter: drop-shadow(0 10px 0 #060501); }}
  .hl-gold {{ display: block; font-size: 92px; font-weight: 900; color: #ffe033; -webkit-text-stroke: 18px #060501; paint-order: stroke fill; filter: drop-shadow(0 10px 0 #060501); margin-top: 6px; }}
  .prop-top {{ position: absolute; left: 46%; top: 645px; transform: translateX(-50%) rotate(-3deg); height: 290px; filter: drop-shadow(0 16px 18px rgba(0,0,0,0.52)); }}
  .char-left {{ position: absolute; left: 8px; bottom: 480px; height: 690px; filter: drop-shadow(0 16px 18px rgba(0,0,0,0.52)); transform: rotate(-2deg); }}
  .char-right {{ position: absolute; right: 92px; bottom: 490px; height: 685px; filter: drop-shadow(0 16px 18px rgba(0,0,0,0.52)); transform: rotate(2deg); }}
  .prop-mid {{ position: absolute; left: 47%; bottom: 465px; transform: translateX(-50%); height: 415px; filter: drop-shadow(0 14px 14px rgba(0,0,0,0.55)); }}
  .fact-badge {{ position: absolute; left: 54px; right: 150px; bottom: 335px; background: #fcf9f5; border: 10px solid #060501; border-radius: 30px; padding: 16px 28px; text-align: center; box-shadow: 0 12px 0 #060501; }}
  .fact-top {{ font-size: 48px; font-weight: 900; color: #060501; line-height: 1.0; white-space: nowrap; }}
  .fact-top span {{ color: {accent_hex}; }}
  .fact-sub {{ font-size: 22px; font-weight: 800; color: #1c2544; margin-top: 6px; }}
</style></head><body>
  {extra_imgs}
  <div class="watermark">{handle}</div>
  {pill_block}
  <div class="headline"><span class="hl-white">{hl_white}</span><span class="hl-gold">{hl_gold}</span></div>
  {fact_block}
</body></html>"""

    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: {w}px; height: {h}px; overflow: hidden; position: relative; font-family: {font_family}; background: {bg_hex}; }}
  .bg-sky {{ position: absolute; inset: 0; background-position: center; background-size: cover; filter: saturate(1.12) contrast(1.06); }}
  .bg-vignette {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(8,14,28,0.86) 0%, rgba(8,14,28,0.52) 52%, rgba(8,14,28,0.22) 100%); }}
  .prop-top {{ position: absolute; right: 150px; top: 32px; transform: rotate(-4deg); height: 220px; filter: drop-shadow(0 18px 20px rgba(0,0,0,0.52)); }}
  .char-left {{ position: absolute; right: 225px; bottom: -16px; height: 485px; filter: drop-shadow(0 14px 16px rgba(0,0,0,0.55)); }}
  .char-right {{ position: absolute; right: -8px; bottom: -16px; height: 482px; filter: drop-shadow(0 14px 16px rgba(0,0,0,0.55)); }}
  .prop-mid {{ position: absolute; right: 150px; bottom: 8px; height: 290px; filter: drop-shadow(0 14px 16px rgba(0,0,0,0.55)); }}
  .watermark {{ position: absolute; top: 26px; right: 32px; padding: 6px 16px; border-radius: 999px; background: rgba(6,5,1,0.58); border: 2px solid rgba(252,249,245,0.65); color: #fcf9f5; font-size: 18px; font-weight: 800; }}
  .left-col {{ position: absolute; left: 52px; top: 56px; width: 660px; }}
  .top-pill {{ display: inline-block; background: {accent_hex}; color: #fcf9f5; border: 6px solid #060501; border-radius: 999px; padding: 8px 26px; font-size: 24px; font-weight: 900; box-shadow: 0 8px 0 #060501; }}
  .hl-white {{ display: block; font-size: 64px; font-weight: 900; color: #fcf9f5; line-height: 0.96; -webkit-text-stroke: 14px #060501; paint-order: stroke fill; filter: drop-shadow(0 8px 0 #060501); margin-top: 22px; }}
  .hl-gold {{ display: block; font-size: 68px; font-weight: 900; color: #ffe033; line-height: 0.96; -webkit-text-stroke: 14px #060501; paint-order: stroke fill; filter: drop-shadow(0 8px 0 #060501); margin-top: 8px; }}
  .fact-badge {{ display: inline-block; margin-top: 28px; background: #fcf9f5; border: 8px solid #060501; border-radius: 24px; padding: 14px 28px; box-shadow: 0 10px 0 #060501; }}
  .fact-top {{ font-size: 38px; font-weight: 900; color: #060501; line-height: 1.0; }}
  .fact-top span {{ color: {accent_hex}; }}
  .fact-sub {{ font-size: 19px; font-weight: 800; color: #1c2544; margin-top: 6px; }}
</style></head><body>
  {extra_imgs}
  <div class="watermark">{handle}</div>
  <div class="left-col">
    {pill_block}
    <span class="hl-white">{hl_white}</span><span class="hl-gold">{hl_gold}</span>
    {fact_block}
  </div>
</body></html>"""


def generate_srt_and_covers(
    video_dir: Path,
    cover_cfg: dict[str, Any],
    channel_cfg: dict[str, Any] | None = None,
) -> list[Path]:
    repo_root = find_repo_root(video_dir)
    eff = load_effective_config(video_dir, repo_root=repo_root)
    if channel_cfg:
        eff.update(channel_cfg)

    palette = eff.get("palette", {})
    merged_cover = {
        "bg_hex": palette.get("bg_hex", "#144bb4"),
        "accent_hex": palette.get("accent_hex", "#d8364b"),
        "font_family": eff.get("caption", {}).get("font_family", '"Poppins", Arial, sans-serif'),
        **cover_cfg,
    }
    handle = eff.get("channel", {}).get("handle") or eff.get("handle") or "@Canal"
    platforms = set(eff.get("channel", {}).get("platforms") or ["shorts", "tiktok", "youtube"])

    build_srt(video_dir)

    targets = []
    if "shorts" in platforms or "reels" in platforms:
        targets.append(("shorts", "capa-shorts-1080x1920.jpg", {"width": 1080, "height": 1920}))
    if "tiktok" in platforms:
        targets.append(("tiktok", "capa-tiktok-1080x1920.jpg", {"width": 1080, "height": 1920}))
    if "youtube" in platforms or not targets:
        targets.append(("youtube", "capa-youtube-1280x720.jpg", {"width": 1280, "height": 720}))

    rel_dir = video_dir.resolve().relative_to(repo_root).as_posix()
    httpd, port = start_server(repo_root)
    base_url = f"http://127.0.0.1:{port}/{rel_dir}"
    created: list[Path] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for kind, out_name, dims in targets:
                out_path = video_dir / out_name
                page = browser.new_page(viewport=dims)
                page.set_content(cover_html(video_dir, base_url, kind, merged_cover, handle), wait_until="networkidle")
                page.wait_for_timeout(200)
                page.screenshot(path=str(out_path), type="jpeg", quality=94)
                page.close()
                created.append(out_path)
                print(f"Cover saved: {out_path} ({dims['width']}x{dims['height']})")
            browser.close()
    finally:
        httpd.shutdown()
    return created
