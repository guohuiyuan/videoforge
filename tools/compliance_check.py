#!/usr/bin/env python3
"""
VideoForge Multi-Platform Compliance Checker (AGPL-3.0)

Checks scripts, subtitles, cover specs, and rendered MP4s against strict domestic platform
review rules (Xiaohongshu / Douyin / WeChat Channels / Bilibili universal video compliance):
  1. No URLs / github.com / domains / QR prompts inside video body & covers
  2. No off-platform or private-domain solicitation words (微信 / QQ / 公众号 / 私信领 / 主页找 / 加群)
  3. No direct overseas AI vendor/model names inside video body (Gemini / GPT / Claude / OpenAI / Anthropic / DeepSeek)
  4. Optional MP4 inspection via ffprobe (video/audio streams + duration + faststart moov check)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("URL / Domain", re.compile(r"(https?://|www\.|github\.com|[a-zA-Z0-9-]+\.(com|cn|io|dev|org|moe)\b)", re.I)),
    ("Private Domain / Off-Platform", re.compile(r"(微信|wechat|公众号|小绿书|QQ群|群友|加群|私信领|主页找|评论区链接|第三方公益站|知乎)", re.I)),
    ("Overseas Model / Vendor", re.compile(r"\b(Gemini|ChatGPT|GPT-?\d*|Claude|OpenAI|Anthropic|DeepSeek)\b", re.I)),
]


def check_text_file(path: Path) -> list[tuple[int, str, str]]:
    hits: list[tuple[int, str, str]] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule_name, pattern in RULES:
            for m in pattern.finditer(line):
                hits.append((lineno, rule_name, m.group(0)))
    return hits


def check_mp4(path: Path) -> list[str]:
    issues: list[str] = []
    if not path.is_file():
        return [f"File not found: {path}"]
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate",
            "-of", "json", str(path),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return [f"ffprobe failed: {proc.stderr.strip()}"]
    info = json.loads(proc.stdout)
    streams = info.get("streams", [])
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    if not has_video:
        issues.append("Missing video stream")
    if not has_audio:
        issues.append("Missing audio stream")

    # Faststart check: 'moov' atom should appear before 'mdat' in first 128 KB
    head = path.read_bytes()[:131072]
    moov_idx = head.find(b"moov")
    mdat_idx = head.find(b"mdat")
    if moov_idx == -1 or (mdat_idx != -1 and moov_idx > mdat_idx):
        issues.append("MP4 is NOT faststart (moov atom not at file head — run tools/faststart_pack.py)")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Check scripts/data/MP4 for multi-platform compliance")
    parser.add_argument("files", nargs="*", help="Text/script/TSX/JSON files to scan")
    parser.add_argument("--mp4", help="Optional rendered MP4 path to verify streams & faststart")
    args = parser.parse_args()

    failed = False
    for f in args.files:
        p = Path(f)
        if not p.is_file():
            print(f"[SKIP] Not a file: {p}")
            continue
        hits = check_text_file(p)
        if hits:
            failed = True
            print(f"[FAIL] {p} ({len(hits)} compliance hits):")
            for lineno, rule, token in hits:
                print(f"  L{lineno}: [{rule}] -> {token}")
        else:
            print(f"[PASS] {p}")

    if args.mp4:
        issues = check_mp4(Path(args.mp4))
        if issues:
            failed = True
            print(f"[FAIL] MP4 {args.mp4}:")
            for iss in issues:
                print(f"  - {iss}")
        else:
            print(f"[PASS] MP4 {args.mp4} (video+audio+faststart OK)")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
