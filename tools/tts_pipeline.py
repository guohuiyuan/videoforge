#!/usr/bin/env python3
"""
VideoForge Unified TTS + Loudness (-16 LUFS) + Timeline + 30fps Lip-Sync Pipeline (AGPL-3.0)

Combines the best of know2video (per-beat normalized MP3 + exact ffprobe timeline)
and addictive-storytelling (optional cold-open offset, stitched master VO, and 30fps RMS lip-sync curve
for Three.js 3D Voxel characters — strictly pure 1.00x speed with zero atempo timbre distortion).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import re
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path

TAG_RE = re.compile(r"\[[^\]]+\]")


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def detect_leading_silence(path: Path) -> float:
    proc = subprocess.run(
        ["ffmpeg", "-i", str(path), "-af", "silencedetect=noise=-45dB:d=0.10", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    m = re.search(r"silence_start:\s*([0-9.]+).*?silence_end:\s*([0-9.]+)", proc.stderr, re.S)
    if m and float(m.group(1)) <= 0.05:
        return float(m.group(2))
    return 0.0


def synthesize_raw(latent_py: Path, voice: str, stem: str, line: str, raw_mp3: Path) -> None:
    if raw_mp3.exists() and raw_mp3.stat().st_size > 4096:
        return
    last_err = ""
    for attempt in range(1, 6):
        try:
            proc = subprocess.run(
                [sys.executable, str(latent_py), "tts", "--voice", voice, "--text", line, "-o", str(raw_mp3), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=65,
            )
            if proc.returncode == 0 and raw_mp3.exists() and raw_mp3.stat().st_size > 4096:
                return
            last_err = (proc.stderr or proc.stdout).strip()[:180]
        except subprocess.TimeoutExpired:
            last_err = "timeout(65s)"
        print(f"[RETRY] {stem} attempt {attempt}/5: {last_err}", flush=True)
        time.sleep(2 * attempt)
    raise RuntimeError(f"TTS failed on {stem}: {last_err}")


def compute_lip_sync_curve(audio_path: Path, fps: int, cold_open_frames: int) -> list[float]:
    """Decode audio to 16kHz mono PCM via ffmpeg and compute smoothed per-frame RMS (0.0..1.0)."""
    tmp_wav = audio_path.with_suffix(".lipsync_tmp.wav")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(audio_path), "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(tmp_wav)],
            check=True,
            capture_output=True,
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            raw = wf.readframes(n_frames)
        samples = struct.unpack(f"<{n_frames}h", raw)
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink()

    spf = max(1, sr // fps)
    rms_vals: list[float] = []
    for i in range(0, len(samples), spf):
        chunk = samples[i : i + spf]
        if not chunk:
            break
        mean_sq = sum(s * s for s in chunk) / len(chunk)
        rms_vals.append(math.sqrt(mean_sq) / 32768.0)

    if not rms_vals:
        return [0.0] * cold_open_frames

    # Robust normalization at 95th percentile so loud peaks don't crush normal speech
    sorted_vals = sorted(rms_vals)
    p95 = max(0.02, sorted_vals[int(len(sorted_vals) * 0.95)])
    norm = [min(1.0, round(v / p95, 3)) for v in rms_vals]

    # 3-tap smoothing to prevent jaw jitter
    smoothed: list[float] = []
    for i, val in enumerate(norm):
        prev_v = norm[i - 1] if i > 0 else val
        next_v = norm[i + 1] if i + 1 < len(norm) else val
        smoothed.append(round(0.25 * prev_v + 0.50 * val + 0.25 * next_v, 3))

    return [0.0] * cold_open_frames + smoothed


def stitch_master_vo(beats: list[dict], out_dir: Path, stitch_path: Path, pad_sec: float) -> None:
    """Concatenate normalized beat MP3s with exact silence padding into one master VO track."""
    tmp_dir = stitch_path.parent / "_stitch_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    sil_wav = tmp_dir / "pad.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
            "-t", f"{pad_sec:.3f}", "-c:a", "pcm_s16le", str(sil_wav),
        ],
        check=True,
        capture_output=True,
    )
    list_file = tmp_dir / "concat.txt"
    entries: list[str] = []
    for i, b in enumerate(beats):
        beat_mp3 = out_dir / f"{b['stem']}.mp3"
        beat_wav = tmp_dir / f"{b['stem']}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(beat_mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(beat_wav)],
            check=True,
            capture_output=True,
        )
        entries.append(f"file '{beat_wav.as_posix()}'")
        if pad_sec > 0 and i < len(beats) - 1:
            entries.append(f"file '{sil_wav.as_posix()}'")
    list_file.write_text("\n".join(entries) + "\n", encoding="utf-8")

    stitch_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
            "-c:a", "libmp3lame", "-b:a", "192k", str(stitch_path),
        ],
        check=True,
        capture_output=True,
    )
    for f in tmp_dir.glob("*"):
        f.unlink()
    tmp_dir.rmdir()


def main() -> int:
    parser = argparse.ArgumentParser(description="VideoForge Unified TTS + Timeline + Lip-Sync Pipeline")
    parser.add_argument("--script", required=True, help="Narration script file (one beat per non-comment line)")
    parser.add_argument("--out-dir", required=True, help="Output dir for per-beat normalized MP3s")
    parser.add_argument("--raw-dir", help="Cache dir for raw TTS MP3s (default: <script_dir>/vo_raw)")
    parser.add_argument("--timeline", required=True, help="Output timeline.json path")
    parser.add_argument("--voice", default="voice-120", help="Latent Audio voice slug (default: voice-120)")
    parser.add_argument("--fps", type=int, default=30, help="Video FPS (default: 30)")
    parser.add_argument("--pad-sec", type=float, default=0.22, help="Breathing tail per beat in seconds")
    parser.add_argument("--cold-open-sec", type=float, default=0.0, help="Cold-open duration before VO starts")
    parser.add_argument("--workers", type=int, default=2, help="Concurrent TTS workers")
    parser.add_argument("--bgm", default="audio/bgm/lofi-editorial.mp3", help="Default BGM relative path")
    parser.add_argument("--stitch", help="Optional path to stitch all beats into one master VO MP3")
    parser.add_argument("--lip-sync", help="Optional path to emit 30fps RMS lipSync.json (requires --stitch)")
    args = parser.parse_args()

    root = Path.cwd()
    latent_py = Path(__file__).resolve().parent / "latent_media.py"
    if not latent_py.is_file():
        raise FileNotFoundError(f"latent_media.py not found at {latent_py}")

    script_path = Path(args.script).resolve()
    out_dir = Path(args.out_dir).resolve()
    raw_dir = Path(args.raw_dir).resolve() if args.raw_dir else script_path.parent / "vo_raw"
    timeline_path = Path(args.timeline).resolve()
    public_dir = root / "public"

    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    timeline_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        ln.strip()
        for ln in script_path.read_text(encoding="utf-8-sig").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]

    def process_one(item: tuple[int, str]) -> dict:
        idx, line = item
        stem = f"beat_{idx:02d}"
        raw_mp3 = raw_dir / f"{stem}.mp3"
        out_mp3 = out_dir / f"{stem}.mp3"

        synthesize_raw(latent_py, args.voice, stem, line, raw_mp3)

        lead_sil = detect_leading_silence(raw_mp3)
        trim_start = max(0.0, lead_sil - 0.04) if lead_sil > 0.14 else 0.0
        ff_cmd = ["ffmpeg", "-y"]
        if trim_start > 0:
            ff_cmd += ["-ss", f"{trim_start:.3f}"]
        ff_cmd += [
            "-i", str(raw_mp3),
            "-af", "areverse,silenceremove=start_periods=1:start_duration=0.06:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3),
        ]
        subprocess.run(ff_cmd, check=True, capture_output=True)
        dur = ffprobe_dur(out_mp3)
        frames = max(30, math.ceil((dur + args.pad_sec) * args.fps))
        clean = TAG_RE.sub("", line).strip()

        try:
            rel_audio = out_mp3.relative_to(public_dir).as_posix()
        except ValueError:
            rel_audio = out_mp3.as_posix()

        print(f"[VO] {stem} | dur={dur:.2f}s | frames={frames} | {clean[:34]}", flush=True)
        return {
            "index": idx,
            "stem": stem,
            "raw_text": line,
            "subtitle_zh": clean,
            "audio_file": rel_audio,
            "lead_trimmed_sec": round(trim_start, 3),
            "duration_sec": round(dur, 3),
            "pad_sec": args.pad_sec,
            "duration_frames": frames,
        }

    print(f"Synthesizing {len(lines)} beats with voice={args.voice} (workers={args.workers})...", flush=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(process_one, list(enumerate(lines, 1))):
            results.append(res)

    results.sort(key=lambda r: r["index"])
    cold_open_frames = round(args.cold_open_sec * args.fps)
    cursor = cold_open_frames
    for r in results:
        r["start_frame"] = cursor
        cursor += r["duration_frames"]
        r["end_frame"] = cursor

    timeline: dict = {
        "voice": args.voice,
        "fps": args.fps,
        "cold_open_frames": cold_open_frames,
        "total_frames": cursor,
        "total_sec": round(cursor / args.fps, 2),
        "bgm_file": args.bgm,
        "beats": results,
    }

    if args.stitch:
        stitch_path = Path(args.stitch).resolve()
        stitch_master_vo(results, out_dir, stitch_path, args.pad_sec)
        try:
            timeline["master_vo_file"] = stitch_path.relative_to(public_dir).as_posix()
        except ValueError:
            timeline["master_vo_file"] = stitch_path.as_posix()
        print(f"[STITCH] -> {stitch_path} ({ffprobe_dur(stitch_path):.2f}s)", flush=True)

        if args.lip_sync:
            lip_path = Path(args.lip_sync).resolve()
            lip_path.parent.mkdir(parents=True, exist_ok=True)
            curve = compute_lip_sync_curve(stitch_path, args.fps, cold_open_frames)
            lip_path.write_text(json.dumps(curve), encoding="utf-8")
            print(f"[LIPSYNC] -> {lip_path} ({len(curve)} frames @ {args.fps}fps)", flush=True)

    timeline_path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDONE! Total: {timeline['total_sec']}s ({cursor} frames) -> {timeline_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
