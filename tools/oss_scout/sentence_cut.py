#!/usr/bin/env python3
"""
VideoForge · cap-oss-scout · Zhoukan-Rhythm Sentence-Pause Highlight Cutter
Cuts raw source videos for every item in `ranked_data.json` into 1280x720 30fps
`-16 LUFS` clips. Ranks with --reviewed-bounds use the supplied start/end
seconds directly. Other ranks use automatic pause detection:
  1. Adaptive FFmpeg `silencedetect` pass (-34dB -> -28dB -> -23dB)
  2. Automatic 300–3200Hz vocal-band 50ms RMS energy valley detection fallback
     whenever background music prevents silence from dropping below -23dB
  3. Portrait video auto-conversion to 16:9 with blurred ambient sidebars
  4. `-16 LUFS` loudnorm + crisp fade-in/out + exact frame-snapped `clipSec` written
     back to `ranked_data.json`

Usage:
  python tools/oss_scout/sentence_cut.py \
    --data work/snipaste/ranked_data.json \
    --raw-map work/snipaste/raw_mapping.json \
    --out-dir public/clips/snipaste \
    --rel-prefix clips/snipaste \
    --anchors work/snipaste/clip_anchors.json
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import re
import struct
import subprocess
from pathlib import Path


def default_zhoukan_duration(rank: int) -> float:
    if rank <= 3:
        return 30.0
    if rank <= 8:
        return 25.5
    return 22.0


def probe_video_info(src: Path) -> tuple[float, int, int, bool]:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-show_entries", "stream=codec_type,width,height", "-of", "json", str(src),
        ],
        text=True,
    )
    info = json.loads(out)
    dur = float((info.get("format") or {}).get("duration") or 0.0)
    w, h, has_audio = 1280, 720, False
    for st in info.get("streams", []):
        if st.get("codec_type") == "video":
            w = int(st.get("width") or 1280)
            h = int(st.get("height") or 720)
        elif st.get("codec_type") == "audio":
            has_audio = True
    return dur, w, h, has_audio


def detect_silence_pauses(src: Path, total_dur: float) -> tuple[list[tuple[float, float]], str]:
    for thresh, min_d in [("-34dB", 0.28), ("-28dB", 0.22), ("-23dB", 0.18)]:
        proc = subprocess.run(
            ["ffmpeg", "-i", str(src), "-af", f"silencedetect=noise={thresh}:d={min_d}", "-f", "null", "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        starts = [float(m) for m in re.findall(r"silence_start:\s*([0-9.]+)", proc.stderr)]
        ends = [float(m) for m in re.findall(r"silence_end:\s*([0-9.]+)", proc.stderr)]
        pauses = [(starts[i], ends[i]) for i in range(min(len(starts), len(ends))) if ends[i] > starts[i]]
        if len(pauses) >= max(4, int(total_dur / 18)):
            return pauses, f"silence({thresh})"
    return [], "none"


def detect_vocal_band_valleys(src: Path, win_start: float, win_dur: float, step_s: float = 0.05) -> list[tuple[float, float, float]]:
    """Extract 300-3200Hz mono PCM and return [(t0, t1, min_db), ...] pause valleys >= 0.20s."""
    sr = 8000
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{win_start:.2f}", "-t", f"{win_dur:.2f}",
        "-i", str(src), "-vn", "-af", "highpass=f=300,lowpass=f=3200",
        "-ac", "1", "-ar", str(sr), "-f", "s16le", "-",
    ]
    pcm = subprocess.run(cmd, capture_output=True).stdout
    n_samples = len(pcm) // 2
    if n_samples < int(sr * 1.0):
        return []
    samples = struct.unpack(f"<{n_samples}h", pcm[: n_samples * 2])
    hop = int(sr * step_s)
    env: list[tuple[float, float]] = []
    for i in range(0, n_samples - hop, hop):
        chunk = samples[i : i + hop]
        rms = math.sqrt(sum(x * x for x in chunk) / len(chunk)) / 32768.0
        env.append((win_start + i / sr, 20.0 * math.log10(max(rms, 1e-6))))

    if not env:
        return []
    dbs = sorted(x[1] for x in env)
    p28 = dbs[int(len(dbs) * 0.28)]
    p75 = dbs[int(len(dbs) * 0.75)]
    thresh = min(p28 + 1.5, p75 - 4.0) if (p75 - p28) >= 4.0 else p28

    valleys: list[tuple[float, float, float]] = []
    run_start: int | None = None
    run_min = 0.0
    for idx, (t, db) in enumerate(env):
        if db <= thresh:
            if run_start is None:
                run_start, run_min = idx, db
            else:
                run_min = min(run_min, db)
        else:
            if run_start is not None and idx - run_start >= 4:
                valleys.append((env[run_start][0], env[idx - 1][0] + step_s, run_min))
            run_start = None
    if run_start is not None and len(env) - run_start >= 4:
        valleys.append((env[run_start][0], env[-1][0] + step_s, run_min))
    return valleys


def snap_to_pauses(src: Path, anchor_s: float, target_dur: float, total_dur: float) -> tuple[float, float, str]:
    pauses, mode = detect_silence_pauses(src, total_dur)
    s_lo, s_hi = max(0.0, anchor_s - 6.5), min(max(0.0, total_dur - 16.0), anchor_s + 6.5)

    def pick(cands_all: list[tuple[float, float]]) -> tuple[float, float, bool, bool]:
        s_cands = [p for p in cands_all if s_lo <= p[1] <= s_hi]
        if s_cands:
            best_s = min(s_cands, key=lambda p: abs(p[1] - anchor_s) - (p[1] - p[0]) * 2.5)
            ss = max(0.0, best_s[1] - 0.08)
        else:
            ss = min(anchor_s, max(0.0, total_dur - target_dur - 0.4))

        ideal_e = min(total_dur - 0.2, ss + target_dur)
        e_lo = ss + max(17.0, target_dur - 5.5)
        e_hi = min(total_dur - 0.15, ss + target_dur + 6.5)
        e_cands = [p for p in cands_all if e_lo <= p[0] <= e_hi]
        if e_cands:
            best_e = min(e_cands, key=lambda p: abs(p[0] - ideal_e) - (p[1] - p[0]) * 3.0)
            ee = min(total_dur - 0.1, best_e[0] + min(0.18, (best_e[1] - best_e[0]) * 0.6))
        else:
            ee = ideal_e
        return ss, ee, bool(s_cands), bool(e_cands)

    ss, ee, s_ok, e_ok = pick(pauses)
    # Fallback to 300-3200Hz vocal-band valley detector if either edge missed silence (e.g. continuous BGM)
    if not (s_ok and e_ok):
        win_start = max(0.0, anchor_s - 7.0)
        win_dur = min(total_dur - win_start, target_dur + 16.0)
        valleys = [(v[0], v[1]) for v in detect_vocal_band_valleys(src, win_start, win_dur)]
        if valleys:
            ss2, ee2, s_ok2, e_ok2 = pick(valleys)
            if (int(s_ok2) + int(e_ok2)) >= (int(s_ok) + int(e_ok)):
                ss, ee, s_ok, e_ok = ss2, ee2, s_ok2, e_ok2
                mode = "vocal-band(300-3200Hz)"

    dur = round((ee - ss) * 30) / 30.0
    dur = max(14.0, min(dur, max(1.0, total_dur - ss - 0.1)))
    return round(ss, 2), round(dur, 2), f"{mode} S={s_ok} E={e_ok}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut Zhoukan-rhythm sentence-pause-aligned highlight clips.")
    parser.add_argument("--data", required=True, help="Path to ranked_data.json")
    parser.add_argument("--raw-map", required=True, help="JSON mapping rank (str) -> {file, ...}")
    parser.add_argument("--out-dir", required=True, help="Output directory for clips (under public/)")
    parser.add_argument("--rel-prefix", required=True, help="Relative staticFile prefix (e.g. clips/snipaste)")
    parser.add_argument("--anchors", default="", help="Optional JSON mapping rank (str) -> [anchorSec, targetDurSec]")
    parser.add_argument("--reviewed-bounds", default="", help="Optional transcript-reviewed rank -> [startSec, endSec], overriding automatic pause cuts")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    data_path = Path(args.data)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    raw_map = json.loads(Path(args.raw_map).read_text(encoding="utf-8"))
    anchors = json.loads(Path(args.anchors).read_text(encoding="utf-8")) if args.anchors else {}
    reviewed_bounds = json.loads(Path(args.reviewed_bounds).read_text(encoding="utf-8")) if args.reviewed_bounds else {}

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = args.rel_prefix.rstrip("/")

    def process_one(item: dict) -> tuple:
        rank = int(item["rank"])
        src = Path(raw_map[str(rank)]["file"])
        total_dur, w, h, has_audio = probe_video_info(src)
        if str(rank) in reviewed_bounds:
            reviewed_start, reviewed_end = map(float, reviewed_bounds[str(rank)])
            if not 0 <= reviewed_start < reviewed_end <= total_dur:
                raise ValueError(f"Invalid reviewed bounds for rank {rank}: {reviewed_bounds[str(rank)]}")
            ss = round(reviewed_start * 30) / 30
            dur = round((reviewed_end - ss) * 30) / 30
            if dur <= 0:
                raise ValueError(f"Reviewed cut for rank {rank} is empty at 30 fps")
            mode = "transcript-reviewed"
        else:
            if str(rank) in anchors:
                anchor_s, target_dur = map(float, anchors[str(rank)][:2])
            else:
                target_dur = float(item.get("clipSec") or default_zhoukan_duration(rank))
                anchor_s = min(max(6.0, total_dur * 0.22), max(0.0, total_dur - target_dur - 1.0))
            ss, dur, mode = snap_to_pauses(src, anchor_s, target_dur, total_dur) if has_audio else (
                round(anchor_s, 2), round(min(target_dur, max(1.0, total_dur - anchor_s)), 2), "silent-video"
            )

        slug = re.sub(r"[^a-zA-Z0-9]+", "_", (item.get("id") or item["name"]).lower()).strip("_")
        fname = f"rank_{rank:02d}_{slug}.mp4"
        out_path = out_dir / fname

        if h > w:
            vf = (
                "[0:v]split=2[bg][fg];"
                "[bg]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=24:6,eq=brightness=-0.12:saturation=0.85[b];"
                "[fg]scale=-2:720:flags=lanczos[f];"
                "[b][f]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[vout]"
            )
        else:
            vf = (
                "[0:v]scale=1280:720:force_original_aspect_ratio=decrease:flags=lanczos,"
                "pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=#101824,fps=30,format=yuv420p[vout]"
            )

        fade_out_st = max(0.1, dur - 0.30)
        cmd = ["ffmpeg", "-y", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}", "-i", str(src)]
        if has_audio:
            af = f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.16,afade=t=out:st={fade_out_st:.2f}:d=0.30"
            cmd += ["-filter_complex", vf, "-map", "[vout]", "-map", "0:a:0", "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k"]
        else:
            cmd += ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                    "-filter_complex", vf, "-map", "[vout]", "-map", "1:a:0", "-c:a", "aac", "-b:a", "128k"]

        cmd += ["-c:v", "libx264", "-preset", "fast", "-crf", "20", "-g", "30", "-movflags", "+faststart", str(out_path)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return (rank, item["name"], ss, dur, mode, f"{prefix}/{fname}", out_path.stat().st_size // 1024)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        rows = sorted(ex.map(process_one, data.get("mainRank", [])))

    by_rank = {int(x["rank"]): x for x in data.get("mainRank", [])}
    for rank, name, ss, dur, mode, clip_rel, kb in rows:
        by_rank[rank]["clipStartSec"] = ss
        by_rank[rank]["clipSec"] = dur
        by_rank[rank]["clipFile"] = clip_rel
        print(f"[CLIP] #{rank:02d} {name:16s} | ss={ss:6.2f}s dur={dur:5.2f}s | {mode:32s} | {kb:>5} KB")

    data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated clipSec/clipStartSec/clipFile in {data_path}")


if __name__ == "__main__":
    main()
