#!/usr/bin/env python3
"""
VideoForge Faststart Packer (AGPL-3.0)
Remuxes an MP4 with `-movflags +faststart` so Xiaohongshu / Douyin / Bilibili web players
never fail stream probing, then prints a concise ffprobe delivery summary.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Remux MP4 with +faststart and print stream summary")
    parser.add_argument("input", help="Input MP4 path")
    parser.add_argument("-o", "--output", help="Output MP4 path (omit to replace in place)")
    args = parser.parse_args()

    src = Path(args.input).resolve()
    if not src.is_file():
        print(f"Input not found: {src}", file=sys.stderr)
        return 1

    in_place = args.output is None
    dst = src.with_suffix(".faststart_tmp.mp4") if in_place else Path(args.output).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(src), "-c", "copy", "-movflags", "+faststart", str(dst)],
        check=True,
        capture_output=True,
    )
    if in_place:
        dst.replace(src)
        final = src
    else:
        final = dst

    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate",
            "-of", "json", str(final),
        ],
        text=True,
    )
    info = json.loads(out)
    fmt = info["format"]
    dur = float(fmt["duration"])
    size_mb = int(fmt["size"]) / (1024 * 1024)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    print(
        f"[OK] {final} | {v.get('width')}x{v.get('height')} @ {v.get('r_frame_rate')}fps "
        f"| {v.get('codec_name')}+{a.get('codec_name')} {a.get('sample_rate')}Hz "
        f"| {dur:.2f}s | {size_mb:.2f} MB | +faststart"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
