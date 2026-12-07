"""Pipeline unificado de QA pós-render: ffprobe, flash_check, ebur128 e final_qa_sheet."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from .config_loader import find_repo_root, load_effective_config


def probe_video(mp4_path: Path) -> dict[str, Any]:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_format", "-show_streams",
            "-of", "json", str(mp4_path),
        ],
        text=True,
    )
    data = json.loads(out)
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    num, _, den = str(v_stream.get("r_frame_rate", "0/1")).partition("/")
    fps = round(float(num) / float(den or 1), 3)
    return {
        "duration": round(float(data.get("format", {}).get("duration", 0.0)), 3),
        "width": int(v_stream.get("width", 0)),
        "height": int(v_stream.get("height", 0)),
        "fps": fps,
        "v_codec": v_stream.get("codec_name"),
        "a_codec": a_stream.get("codec_name"),
    }


def check_loudness(mp4_path: Path) -> dict[str, float | None]:
    proc = subprocess.run(
        ["ffmpeg", "-i", str(mp4_path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    m_i = re.findall(r"\bI:\s*(-?\d+(?:\.\d+)?)\s*LUFS", proc.stderr)
    m_tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", proc.stderr)
    return {
        "integrated_lufs": float(m_i[-1]) if m_i else None,
        "true_peak_dbfs": float(m_tp[-1]) if m_tp else None,
    }


def run_flash_check(mp4_path: Path, repo_root: Path) -> dict[str, Any]:
    script = repo_root / ".agents" / "skills" / "still-to-film" / "scripts" / "flash_check.py"
    if not script.is_file():
        return {"ran": False, "ok": True, "note": "flash_check.py not found"}
    proc = subprocess.run(
        [sys.executable, str(script), str(mp4_path)],
        capture_output=True,
        text=True,
    )
    txt = (proc.stdout + "\n" + proc.stderr).strip()
    ok = proc.returncode == 0 and ("no flashes" in txt.lower() or "pass" in txt.lower() or "ok" in txt.lower() or "flash" not in txt.lower())
    return {"ran": True, "ok": ok, "returncode": proc.returncode, "output": txt[:500]}


def build_final_qa_sheet(video_dir: Path, mp4_path: Path, duration: float, width: int, height: int) -> Path:
    qa_tmp = video_dir / "tmp_qa_frames"
    qa_tmp.mkdir(exist_ok=True)
    imgs: list[tuple[float, Path]] = []
    for idx in range(1, 13):
        ts = round(max(0.05, min(max(0.1, duration - 0.1), (idx - 0.5) * (duration / 12.0))), 2)
        out_jpg = qa_tmp / f"qa_{idx:02d}.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", str(mp4_path), "-frames:v", "1", "-q:v", "3", str(out_jpg)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        imgs.append((ts, out_jpg))

    cols = 4 if height >= width else 3
    rows = (len(imgs) + cols - 1) // cols
    cw = 270 if height >= width else 426
    ch = max(120, int(round(cw * (height / max(1, width)))))
    sheet = Image.new("RGB", (cw * cols, ch * rows), (12, 16, 22))
    draw = ImageDraw.Draw(sheet)
    for i, (ts, jpg) in enumerate(imgs):
        im = Image.open(jpg).resize((cw, ch))
        r, c = divmod(i, cols)
        sheet.paste(im, (c * cw, r * ch))
        draw.rectangle([c * cw + 6, r * ch + 6, c * cw + 125, r * ch + 30], fill=(0, 0, 0))
        draw.text((c * cw + 12, r * ch + 10), f"t={ts:.2f}s", fill=(154, 232, 196))

    out_sheet = video_dir / "final_qa_sheet.jpg"
    sheet.save(out_sheet, quality=92)
    for _, jpg in imgs:
        jpg.unlink(missing_ok=True)
    qa_tmp.rmdir()
    return out_sheet


def cleanup_tmp(video_dir: Path) -> int:
    removed = 0
    for p in video_dir.glob("tmp_*"):
        if p.is_file():
            p.unlink(missing_ok=True)
            removed += 1
    return removed


def run_qa(video_dir: Path, mp4_name: str | None = None) -> dict[str, Any]:
    repo_root = find_repo_root(video_dir)
    eff = load_effective_config(video_dir, repo_root=repo_root)
    mp4_file = video_dir / (mp4_name or eff.get("mp4_name") or f"{video_dir.name}.mp4")
    if not mp4_file.is_file():
        mp4s = sorted(video_dir.glob("*.mp4"))
        if not mp4s:
            raise FileNotFoundError(f"Nenhum MP4 encontrado em {video_dir}")
        mp4_file = mp4s[0]

    exp_res = eff.get("resolution", [1080, 1920])
    exp_w, exp_h = int(exp_res[0]), int(exp_res[1])
    exp_fps = float(eff.get("fps", 30))
    target_lufs = float(eff.get("audio", {}).get("target_lufs", -15.0))

    info = probe_video(mp4_file)
    loud = check_loudness(mp4_file)
    flash = run_flash_check(mp4_file, repo_root)
    qa_sheet = build_final_qa_sheet(video_dir, mp4_file, info["duration"], info["width"], info["height"])
    cleaned = cleanup_tmp(video_dir)

    lufs_val = loud["integrated_lufs"]
    lufs_ok = lufs_val is not None and abs(lufs_val - target_lufs) <= 3.0
    passed = (
        info["width"] == exp_w
        and info["height"] == exp_h
        and abs(info["fps"] - exp_fps) <= 0.1
        and info["v_codec"] == "h264"
        and info["a_codec"] == "aac"
        and flash["ok"]
        and lufs_ok
    )

    report = {
        "passed": passed,
        "mp4": str(mp4_file),
        "probe": info,
        "expected": {"width": exp_w, "height": exp_h, "fps": exp_fps, "target_lufs": target_lufs},
        "loudness": loud,
        "flash_check": flash,
        "final_qa_sheet": str(qa_sheet),
        "tmp_cleaned": cleaned,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir", nargs="?", default=".")
    ap.add_argument("--mp4", default=None)
    args = ap.parse_args()
    rep = run_qa(Path(args.video_dir).resolve(), mp4_name=args.mp4)
    raise SystemExit(0 if rep["passed"] else 1)


if __name__ == "__main__":
    main()
