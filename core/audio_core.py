"""Pipeline unificado de áudio (edge-tts ou instrumental), legendas e mixagem LUFS."""
from __future__ import annotations

import asyncio
import json
import math
import re
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np

from .config_loader import load_effective_config

SR = 44100


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def make_silence(path: Path, dur_s: float, sr: int = SR) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=mono",
            "-t", f"{max(0.01, dur_s):.4f}", str(path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def restore_punctuation(words: list[dict[str, Any]], orig_tokens: list[str]) -> None:
    oi = 0
    for w in words:
        clean_w = re.sub(r"[^\wÀ-ÿ]", "", w["text"]).lower()
        for k in range(oi, min(len(orig_tokens), oi + 4)):
            clean_o = re.sub(r"[^\wÀ-ÿ]", "", orig_tokens[k]).lower()
            if clean_o == clean_w or (clean_w and clean_o.startswith(clean_w)):
                w["text"] = orig_tokens[k]
                oi = k + 1
                break


def split_caption_chunks(
    words: list[dict[str, Any]],
    beat_end: float,
    *,
    max_words: int = 3,
    uppercase: bool = False,
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    i = 0
    while i < len(words):
        w0 = words[i]["text"]
        take = min(2, max_words)
        if max_words >= 3 and i + 2 < len(words):
            w1 = words[i + 1]["text"]
            if w0.endswith((".", "!", "?", ":")):
                take = 1
            elif w1.endswith((".", "!", "?", ":", ",")):
                take = 2
            elif len(w0) + len(w1) + len(words[i + 2]["text"]) <= 18:
                take = 3
        elif i + 1 < len(words):
            take = 1 if w0.endswith((".", "!", "?", ":")) else min(2, max_words)
        else:
            take = 1

        grp = words[i : i + take]
        c_start = grp[0]["start"]
        c_end = words[i + take]["start"] if i + take < len(words) else beat_end
        c_end = max(c_start + 0.13, c_end)
        text = " ".join(w["text"] for w in grp)
        if uppercase:
            text = text.upper()
        chunks.append(
            {
                "beat_id": grp[0].get("beat_id", grp[0].get("shot_id", 1)),
                "start": round(c_start, 3),
                "end": round(c_end, 3),
                "text": text,
            }
        )
        i += take
    return chunks


def _build_instrumental_timings(
    audio_dir: Path,
    beats: list[dict[str, Any]],
    *,
    fps: int,
) -> dict[str, Any]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    cursor = 0.0
    beat_timings = []
    for idx, b in enumerate(beats, 1):
        bid = int(b.get("id", idx))
        dur = float(b.get("duration", 2.0))
        b_start = round(cursor, 3)
        b_end = round(cursor + dur, 3)
        beat_timings.append(
            {
                "id": bid,
                "name": b.get("name", f"beat_{bid}"),
                "start": b_start,
                "end": b_end,
                "duration": round(dur, 3),
            }
        )
        cursor = b_end + float(b.get("pause_after", 0.0))

    total_duration = round(max(0.5, cursor), 3)
    make_silence(audio_dir / "naracao.wav", total_duration)
    meta = {
        "voice": None,
        "requires_voice": False,
        "fps": fps,
        "total_duration": total_duration,
        "total_frames": int(math.ceil(total_duration * fps)),
        "beats": beat_timings,
        "captions": [],
        "words": [],
    }
    (audio_dir / "naracao_timings.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


async def synth_all_beats(
    audio_dir: Path,
    beats: list[dict[str, Any]],
    *,
    voice: str,
    rate: str,
    pitch: str,
    fps: int,
    max_words: int = 3,
    uppercase: bool = False,
    captions_enabled: bool = True,
) -> dict[str, Any]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = audio_dir / "parts"
    parts_dir.mkdir(exist_ok=True)

    lead_in = 0.08
    cursor = lead_in
    beat_timings: list[dict[str, Any]] = []
    word_timings: list[dict[str, Any]] = []
    caption_cues: list[dict[str, Any]] = []
    concat_inputs: list[Path] = []

    lead_wav = parts_dir / "00_lead.wav"
    make_silence(lead_wav, lead_in)
    concat_inputs.append(lead_wav)

    for idx, beat in enumerate(beats, 1):
        bid = int(beat.get("id", idx))
        mp3_path = parts_dir / f"beat_{bid:02d}.mp3"
        wav_path = parts_dir / f"beat_{bid:02d}.wav"
        communicate = edge_tts.Communicate(
            beat["tts"], voice, rate=rate, pitch=pitch, boundary="WordBoundary"
        )
        words: list[dict[str, Any]] = []
        with open(mp3_path, "wb") as f:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    offset_s = chunk["offset"] / 10_000_000.0
                    dur_s = chunk["duration"] / 10_000_000.0
                    words.append(
                        {
                            "text": chunk["text"],
                            "start": round(cursor + offset_s, 3),
                            "end": round(cursor + offset_s + dur_s, 3),
                            "beat_id": bid,
                        }
                    )

        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(mp3_path),
                "-af", "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB",
                "-ar", str(SR), "-ac", "1", str(wav_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        dur = probe_duration(wav_path)
        b_start = round(cursor, 3)
        b_end = round(cursor + dur, 3)
        restore_punctuation(words, beat["tts"].split())
        beat_timings.append(
            {
                "id": bid,
                "name": beat.get("name", f"beat_{bid}"),
                "start": b_start,
                "end": b_end,
                "duration": round(dur, 3),
            }
        )
        word_timings.extend(words)
        if captions_enabled:
            caption_cues.extend(
                split_caption_chunks(words, b_end, max_words=max_words, uppercase=uppercase)
            )
        concat_inputs.append(wav_path)

        pause_after = float(beat.get("pause_after", 0.12))
        sil_wav = parts_dir / f"sil_{bid:02d}.wav"
        make_silence(sil_wav, pause_after)
        concat_inputs.append(sil_wav)
        cursor = b_end + pause_after

    concat_txt = parts_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in concat_inputs) + "\n",
        encoding="utf-8",
    )

    nar_wav = audio_dir / "naracao.wav"
    nar_mp3 = audio_dir / "naracao.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:a", "pcm_s16le", str(nar_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(nar_wav), "-b:a", "192k", str(nar_mp3)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    total_duration = round(probe_duration(nar_wav), 3)
    meta = {
        "voice": voice,
        "rate": rate,
        "pitch": pitch,
        "requires_voice": True,
        "fps": fps,
        "total_duration": total_duration,
        "total_frames": int(math.ceil(total_duration * fps)),
        "beats": beat_timings,
        "captions": caption_cues,
        "words": word_timings,
    }
    (audio_dir / "naracao_timings.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


def save_wav(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def generate_bgm_and_sfx(
    audio_dir: Path,
    meta: dict[str, Any],
    *,
    bpm: float = 126.0,
    chords: list[tuple[float, float, float]] | None = None,
    seed: int = 88,
    target_lufs: float = -15.0,
    requires_voice: bool = True,
    mood: str = "upbeat",
) -> None:
    total = float(meta["total_duration"])
    n = max(1, int(total * SR))
    t = np.linspace(0.0, total, n, endpoint=False)

    if mood == "dark":
        lfo1 = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.08 * t)
        drone = 0.46 * np.sin(2.0 * np.pi * 42.0 * t) + 0.24 * np.sin(2.0 * np.pi * 63.0 * t) * (0.65 + 0.35 * lfo1)
        rng = np.random.default_rng(seed)
        rumble = np.convolve(rng.normal(0.0, 1.0, n), np.ones(420) / 420.0, mode="same") * 0.22
        bgm_sig = drone * 0.16 + rumble * 0.10
    else:
        beat_dur = 60.0 / bpm
        if chords is None:
            chords = [
                (220.00, 277.18, 329.63),
                (164.81, 246.94, 329.63),
                (185.00, 220.00, 277.18),
                (146.83, 220.00, 293.66),
            ]
        bgm = np.zeros(n, dtype=np.float64)
        bar_dur = beat_dur * 4.0
        num_bars = int(math.ceil(total / bar_dur))
        for b in range(num_bars):
            c = chords[b % len(chords)]
            s0 = int(b * bar_dur * SR)
            s1 = min(n, int((b + 1) * bar_dur * SR))
            if s1 <= s0:
                continue
            tb = t[s0:s1] - b * bar_dur
            env = np.minimum(1.0, tb / 0.04) * np.exp(-tb * 0.55)
            pad = sum(0.26 * np.sin(2 * np.pi * f * tb) for f in c) * env
            bass = 0.42 * np.sin(2 * np.pi * (c[0] / 2.0) * tb) * np.exp(-((tb % beat_dur) * 7.5))
            hat_env = np.exp(-((tb % (beat_dur * 0.5)) * 42.0))
            rng = np.random.default_rng(300 + seed + b)
            hat = 0.08 * rng.normal(0.0, 1.0, s1 - s0) * hat_env
            bgm[s0:s1] += pad + bass + hat
        rng_amb = np.random.default_rng(seed)
        amb = np.convolve(rng_amb.normal(0.0, 1.0, n), np.ones(140) / 140.0, mode="same") * (
            0.07 + 0.04 * np.sin(2 * np.pi * t / 4.2)
        )
        bgm_sig = bgm * 0.22 + amb

    fade_out = min(n, int(0.85 * SR))
    bgm_sig[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)
    bgm_wav = audio_dir / "bgm.wav"
    save_wav(bgm_wav, bgm_sig)

    sfx = np.zeros(n, dtype=np.float64)

    def add_pop(ts: float, f0: float = 440.0, f1: float = 170.0, amp: float = 0.24) -> None:
        idx0 = max(0, int(ts * SR))
        m = min(int(0.09 * SR), n - idx0)
        if m <= 0:
            return
        arr = np.linspace(0.0, m / SR, m, endpoint=False)
        phase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, m)) / SR
        sfx[idx0 : idx0 + m] += amp * np.sin(phase) * np.exp(-arr * 34.0)

    def add_whoosh(ts: float, dur_s: float = 0.28, amp: float = 0.24) -> None:
        idx0 = max(0, int(ts * SR))
        m = min(int(dur_s * SR), n - idx0)
        if m <= 0:
            return
        rng_w = np.random.default_rng(int(ts * 100) + 17)
        smooth = np.convolve(rng_w.normal(0.0, 1.0, m), np.ones(28) / 28.0, mode="same")
        env = np.sin(np.pi * np.linspace(0.0, 1.0, m)) ** 1.8
        sfx[idx0 : idx0 + m] += amp * smooth * env

    for idx, item in enumerate(meta.get("beats") or meta.get("shots") or []):
        ts = float(item["start"])
        if idx == 0:
            add_pop(min(total - 0.1, ts + 0.10), 360, 160)
        elif idx % 2 == 1:
            add_whoosh(max(0.0, ts - 0.12))
        else:
            add_pop(ts, 460, 190)

    sfx_wav = audio_dir / "sfx.wav"
    save_wav(sfx_wav, sfx)

    nar_wav = audio_dir / "naracao.wav"
    mix_wav = audio_dir / "mix.wav"
    if requires_voice and nar_wav.is_file():
        filter_str = (
            f"[0:a]volume=1.12[v];[1:a]volume=0.42[m];[2:a]volume=0.82[s];"
            f"[v][m][s]amix=inputs=3:duration=first:normalize=0,"
            f"loudnorm=I={target_lufs:.1f}:TP=-2.0:LRA=6[out]"
        )
        inputs = ["-i", str(nar_wav), "-i", str(bgm_wav), "-i", str(sfx_wav)]
    else:
        filter_str = (
            f"[0:a]volume=1.0[m];[1:a]volume=0.8[s];"
            f"[m][s]amix=inputs=2:duration=first:normalize=0,"
            f"loudnorm=I={target_lufs:.1f}:TP=-2.0:LRA=6[out]"
        )
        inputs = ["-i", str(bgm_wav), "-i", str(sfx_wav)]

    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", filter_str, "-map", "[out]", "-ar", str(SR), "-ac", "2", str(mix_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def run_audio_build(
    video_dir: Path,
    beats: list[dict[str, Any]],
    *,
    bpm: float | None = None,
    chords: list[tuple[float, float, float]] | None = None,
    seed: int = 88,
    mix_only: bool = False,
) -> dict[str, Any]:
    eff = load_effective_config(video_dir)
    audio_cfg = eff.get("audio", {})
    voice_cfg = eff.get("voice", {})
    cap_cfg = eff.get("caption", {})

    requires_voice = bool(audio_cfg.get("requires_voice", True))
    target_lufs = float(audio_cfg.get("target_lufs", -15.0))
    mood = str(audio_cfg.get("bgm_mood", "upbeat"))
    eff_bpm = float(bpm or audio_cfg.get("bpm", 126.0))
    fps = int(eff.get("fps", 30))

    voice_name = str(voice_cfg.get("name", "pt-BR-AntonioNeural"))
    voice_rate = str(voice_cfg.get("rate", "+18%"))
    voice_pitch = str(voice_cfg.get("pitch", "-2Hz"))

    captions_enabled = bool(cap_cfg.get("enabled", True))
    max_words = int(cap_cfg.get("max_words", 3))
    uppercase = bool(cap_cfg.get("uppercase", False))

    audio_dir = video_dir / "audio"
    if mix_only:
        meta = json.loads((audio_dir / "naracao_timings.json").read_text(encoding="utf-8"))
    elif not requires_voice:
        meta = _build_instrumental_timings(audio_dir, beats, fps=fps)
    else:
        meta = asyncio.run(
            synth_all_beats(
                audio_dir,
                beats,
                voice=voice_name,
                rate=voice_rate,
                pitch=voice_pitch,
                fps=fps,
                max_words=max_words,
                uppercase=uppercase,
                captions_enabled=captions_enabled,
            )
        )

    generate_bgm_and_sfx(
        audio_dir,
        meta,
        bpm=eff_bpm,
        chords=chords,
        seed=seed,
        target_lufs=target_lufs,
        requires_voice=requires_voice,
        mood=mood,
    )
    print(
        f"Audio ready: {audio_dir / 'mix.wav'} ({meta['total_duration']}s, "
        f"{len(meta.get('captions', []))} caption chunks, target {target_lufs} LUFS)"
    )
    return meta
