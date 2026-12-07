"""Motor unificado de preview e renderização determinística via Playwright + FFmpeg."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import functools
import hashlib
import http.server
import json
import math
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from .config_loader import find_repo_root, load_effective_config


def get_chromium_args() -> list[str]:
    """Retorna flags WebGL adequadas para Windows (D3D11) ou macOS/Linux."""
    if sys.platform == "win32":
        return ["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"]
    return ["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def start_static_server(root: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root))
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def compute_luma_stats(img: Image.Image) -> tuple[float, float]:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    mean_luma = float(np.mean(luma))
    dark_pct = float(np.mean(luma < 40.0) * 100.0)
    return round(mean_luma, 2), round(dark_pct, 2)


def _pick_sample_times(meta: dict[str, Any], strategy: str) -> list[tuple[str, float]]:
    total = float(meta.get("total_duration", 20.0))
    if strategy == "shots" and meta.get("shots"):
        entries: list[tuple[str, float]] = []
        for s in meta["shots"]:
            dur = float(s["duration"])
            t1 = round(float(s["start"]) + min(0.76, dur * 0.28), 3)
            t2 = round(float(s["start"]) + max(dur * 0.72, dur - 0.68), 3)
            entries.append((f"P{s['id']}a", min(total - 0.05, max(0.0, t1))))
            entries.append((f"P{s['id']}b", min(total - 0.05, max(0.0, t2))))
        return entries[:12]

    if strategy == "beats" and meta.get("beats"):
        beats = meta["beats"]
        raw = [
            0.40,
            min(1.55, total * 0.15),
        ]
        for b in beats[1:]:
            dur = float(b.get("duration", 2.0))
            raw.append(float(b["start"]) + min(1.5, dur * 0.35))
            if len(raw) < 12 and dur > 4.0:
                raw.append(float(b["end"]) - min(1.2, dur * 0.25))
        while len(raw) < 12:
            raw.append((len(raw) + 0.5) * (total / 12.0))
        return [
            (f"Q{i}", round(min(max(0.05, ts), max(0.1, total - 0.05)), 2))
            for i, ts in enumerate(raw[:12], 1)
        ]

    # "even" fallback
    return [
        (f"Q{i}", round((i - 0.5) * (total / 12.0), 2))
        for i in range(1, 13)
    ]


def _resolve_render_params(video_dir: Path, cfg: dict[str, Any] | None) -> dict[str, Any]:
    eff = cfg or load_effective_config(video_dir)
    res = eff.get("resolution", [1080, 1920])
    width = int(eff.get("width", res[0]))
    height = int(eff.get("height", res[1]))
    fps = int(eff.get("fps", 30))
    strategy = str(eff.get("sample_strategy", "beats"))
    compute_luma = bool(eff.get("compute_luma", False))
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "sample_strategy": strategy,
        "compute_luma": compute_luma,
    }


def run_preview(video_dir: Path, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    repo_root = find_repo_root(video_dir)
    params = _resolve_render_params(video_dir, cfg)
    width, height, fps = params["width"], params["height"], params["fps"]

    timings_json = video_dir / "audio" / "naracao_timings.json"
    preview_sheet = video_dir / "preview_sheet.jpg"
    meta = json.loads(timings_json.read_text(encoding="utf-8"))
    samples = _pick_sample_times(meta, params["sample_strategy"])

    httpd, port = start_static_server(repo_root)
    rel_dir = video_dir.resolve().relative_to(repo_root).as_posix()
    url = f"http://127.0.0.1:{port}/{rel_dir}/scene/index.html"
    frames_dir = video_dir / "preview_frames"
    frames_dir.mkdir(exist_ok=True)

    luma_stats: list[dict[str, Any]] = []
    imgs: list[tuple[str, float, Path]] = []
    det_ok = False

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=get_chromium_args())
            page = browser.new_page(viewport={"width": width, "height": height})
            errors: list[str] = []
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.goto(url, wait_until="networkidle")
            page.wait_for_function("window.__ready === true || window.__initError", timeout=45000)
            init_err = page.evaluate("window.__initError || null")
            if init_err:
                raise RuntimeError(f"Scene init error: {init_err}")

            t137 = round(137 / fps, 4)
            page.evaluate(f"window.renderAtTime({t137})")
            h1 = hashlib.sha256(page.screenshot(type="png")).hexdigest()
            page.evaluate("window.renderAtTime(28.5)")
            page.evaluate(f"window.renderAtTime({t137})")
            h2 = hashlib.sha256(page.screenshot(type="png")).hexdigest()
            det_ok = h1 == h2

            for idx, (label, ts) in enumerate(samples, 1):
                page.evaluate(f"window.renderAtTime({ts})")
                out_jpg = frames_dir / f"shot_{idx:02d}.jpg"
                page.screenshot(path=str(out_jpg), type="jpeg", quality=90)
                imgs.append((label, ts, out_jpg))
                if params["compute_luma"]:
                    mean_l, dark_p = compute_luma_stats(Image.open(out_jpg))
                    luma_stats.append({"label": label, "t": ts, "mean_luma": mean_l, "dark_pct": dark_p})

            if errors:
                print("Console errors:", errors, flush=True)
            browser.close()
    finally:
        httpd.shutdown()

    # Grade 4x3 adaptativa conforme proporção (vertical ou horizontal)
    cols = 4 if height >= width else 3
    rows = (len(imgs) + cols - 1) // cols
    cw = 270 if height >= width else 426
    ch = max(120, int(round(cw * (height / width))))
    sheet = Image.new("RGB", (cw * cols, ch * rows), (10, 14, 20))
    draw = ImageDraw.Draw(sheet)
    for i, (label, ts, path) in enumerate(imgs):
        im = Image.open(path).resize((cw, ch))
        r, c = divmod(i, cols)
        sheet.paste(im, (c * cw, r * ch))
        draw.rectangle([c * cw + 6, r * ch + 6, c * cw + 145, r * ch + 30], fill=(0, 0, 0))
        draw.text((c * cw + 12, r * ch + 10), f"{label} t={ts:.2f}s", fill=(255, 224, 51))
    sheet.save(preview_sheet, quality=92)
    print(f"Preview contact sheet saved: {preview_sheet}", flush=True)
    print(f"Determinism f137 OK: {det_ok}", flush=True)

    result = {"determinism_ok": det_ok, "preview_sheet": str(preview_sheet), "frames": len(imgs)}
    if luma_stats:
        avg_luma = round(sum(x["mean_luma"] for x in luma_stats) / len(luma_stats), 2)
        result["avg_luma"] = avg_luma
        (video_dir / "preview_metrics.json").write_text(
            json.dumps({"determinism_ok": det_ok, "avg_luma": avg_luma, "samples": luma_stats}, indent=2),
            encoding="utf-8",
        )
        print(f"Average luma: {avg_luma}", flush=True)
    return result


def _render_worker(
    worker_id: int,
    start_frame: int,
    end_frame: int,
    url: str,
    width: int,
    height: int,
    fps: int,
    seg_path_str: str,
    log_path_str: str,
) -> tuple[int, int]:
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-g", str(fps), "-keyint_min", str(fps), "-pix_fmt", "yuv420p", seg_path_str,
    ]
    count = end_frame - start_frame
    with open(log_path_str, "w", encoding="utf-8") as log_f:
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_f)
        try:
            time.sleep(worker_id * 0.6)
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=get_chromium_args())
                page = browser.new_page(viewport={"width": width, "height": height})
                page.goto(url, wait_until="networkidle")
                page.wait_for_function("window.__ready === true || window.__initError", timeout=45000)
                init_err = page.evaluate("window.__initError || null")
                if init_err:
                    raise RuntimeError(f"Worker {worker_id} init error: {init_err}")
                assert proc.stdin is not None
                for i, frame_idx in enumerate(range(start_frame, end_frame), 1):
                    t = frame_idx / fps
                    page.evaluate(f"window.renderAtTime({t:.4f})")
                    proc.stdin.write(page.screenshot(type="jpeg", quality=92))
                    if i % 150 == 0 or i == count:
                        print(f"[worker {worker_id}] {i}/{count} frames", flush=True)
                proc.stdin.close()
                browser.close()
        finally:
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"Worker {worker_id} ffmpeg failed with code {rc}")
    return worker_id, count


def run_render(video_dir: Path, mp4_name: str, workers: int = 2, cfg: dict[str, Any] | None = None) -> Path:
    repo_root = find_repo_root(video_dir)
    params = _resolve_render_params(video_dir, cfg)
    width, height, fps = params["width"], params["height"], params["fps"]

    timings_json = video_dir / "audio" / "naracao_timings.json"
    audio_mix = video_dir / "audio" / "mix.wav"
    out_mp4 = video_dir / mp4_name

    meta = json.loads(timings_json.read_text(encoding="utf-8"))
    total_duration = float(meta["total_duration"])
    total_frames = int(math.ceil(total_duration * fps))
    httpd, port = start_static_server(repo_root)
    rel_dir = video_dir.resolve().relative_to(repo_root).as_posix()
    url = f"http://127.0.0.1:{port}/{rel_dir}/scene/index.html"
    t0 = time.time()
    chunk = math.ceil(total_frames / max(1, workers))
    seg_paths: list[Path] = []
    log_paths: list[Path] = []
    try:
        with ProcessPoolExecutor(max_workers=max(1, workers)) as ex:
            futures = []
            for w in range(max(1, workers)):
                f0, f1 = w * chunk, min(total_frames, (w + 1) * chunk)
                if f0 >= f1:
                    continue
                seg_p = video_dir / f"tmp_seg_{w}.mp4"
                log_p = video_dir / f"tmp_ffmpeg_{w}.log"
                seg_paths.append(seg_p)
                log_paths.append(log_p)
                futures.append(
                    ex.submit(_render_worker, w, f0, f1, url, width, height, fps, str(seg_p), str(log_p))
                )
            for fut in futures:
                fut.result()
    finally:
        httpd.shutdown()

    segs_txt = video_dir / "tmp_segs.txt"
    segs_txt.write_text("\n".join(f"file '{sp.as_posix()}'" for sp in seg_paths) + "\n", encoding="utf-8")
    concat_log = video_dir / "tmp_ffmpeg_concat.log"
    with open(concat_log, "w", encoding="utf-8") as cf:
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(segs_txt), "-i", str(audio_mix),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=cf,
        )
    for p in seg_paths + log_paths + [segs_txt, concat_log]:
        p.unlink(missing_ok=True)
    print(f"Render complete: {out_mp4} ({total_frames} frames @ {fps}fps in {time.time() - t0:.1f}s)", flush=True)
    return out_mp4


def run_cli(video_dir: Path, mp4_name: str | None = None) -> None:
    eff = load_effective_config(video_dir)
    default_mp4 = mp4_name or eff.get("mp4_name") or f"{video_dir.name}.mp4"
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    if args.preview:
        run_preview(video_dir, cfg=eff)
    if args.render:
        run_render(video_dir, default_mp4, workers=args.workers, cfg=eff)
    if not args.preview and not args.render:
        run_preview(video_dir, cfg=eff)
