#!/usr/bin/env python3
"""
VideoForge · aboutme-pets Transparent Spritesheet Fetcher
Downloads animated transparent WebP spritesheets + normalized manifest.json
from https://github.com/hunmer/aboutme-pets (dsh / dsh1 packs, or any pet pack).

Handles both camelCase (dsh) and PascalCase (dsh1: FrameWidth/Rows/FrameCount/SampleFps)
JSON metadata cleanly so sprites never bleed vertically in Remotion.

Usage:
  python tools/sprite_pack/fetch_aboutme_pets.py
  python tools/sprite_pack/fetch_aboutme_pets.py --out-dir public/pets --force
  python tools/sprite_pack/fetch_aboutme_pets.py --add mypose:dsh:轻快摇摆舞
  python tools/sprite_pack/fetch_aboutme_pets.py --list-pack dsh1
"""

from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

RAW_BASE = "https://raw.githubusercontent.com/hunmer/aboutme-pets/main/pets"
API_BASE = "https://api.github.com/repos/hunmer/aboutme-pets/contents/pets"

# Default curated 12-action Dafeiyu (dsh + dsh1) preset pack
DEFAULT_ACTIONS: list[tuple[str, str, str]] = [
    ("wave", "dsh", "点击回应-元气挥手"),
    ("mutter", "dsh", "碎碎念-对屏碎碎念"),
    ("detective", "dsh1", "换装侦探服思考"),
    ("dance", "dsh", "轻快摇摆舞"),
    ("shock", "dsh1", "惊讶下巴掉"),
    ("conductor", "dsh1", "交响乐指挥"),
    ("coding", "dsh", "写代码"),
    ("cheer", "dsh1", "举荧光棒应援"),
    ("celebrate", "dsh", "工作状态-雀跃庆祝"),
    ("bubble", "dsh", "鲸鱼吐泡泡特效"),
    ("curtsy", "dsh", "女仆屈膝礼仪"),
    ("idle", "dsh", "待机呼吸休闲"),
]


def http_get_bytes(url: str, timeout: int = 25) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "VideoForge-AboutmePets/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def list_remote_actions(pack: str) -> list[str]:
    url = f"{API_BASE}/{urllib.parse.quote(pack)}/spritesheet"
    items = json.loads(http_get_bytes(url).decode("utf-8"))
    names = sorted({Path(it["name"]).stem for it in items if it.get("name", "").endswith(".webp")})
    return names


def normalize_meta(meta: dict, pack: str, slug: str, name: str, rel_prefix: str) -> dict:
    return {
        "pack": pack,
        "name": name,
        "file": f"{rel_prefix.rstrip('/')}/{slug}.webp",
        "frameWidth": int(meta.get("FrameWidth", meta.get("frameWidth", 640))),
        "frameHeight": int(meta.get("FrameHeight", meta.get("frameHeight", 360))),
        "columns": int(meta.get("Columns", meta.get("columns", 8))),
        "rows": int(meta.get("Rows", meta.get("rows", 15))),
        "frameCount": int(meta.get("FrameCount", meta.get("frameCount", 120))),
        "fps": int(meta.get("SampleFps", meta.get("fps", 12))),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch hunmer/aboutme-pets transparent WebP spritesheets.")
    parser.add_argument("--out-dir", default="public/pets", help="Output directory (default: public/pets)")
    parser.add_argument("--rel-prefix", default="pets", help="Relative staticFile prefix (default: pets)")
    parser.add_argument("--avatar-pack", default="dsh", help="Pack to pull avatar.webp from (default: dsh)")
    parser.add_argument(
        "--add",
        action="append",
        default=[],
        help="Extra action in 'slug:pack:action_name' format (repeatable)",
    )
    parser.add_argument("--only-custom", action="store_true", help="Only fetch --add actions, skip defaults")
    parser.add_argument("--force", action="store_true", help="Re-download existing files")
    parser.add_argument("--list-pack", default="", help="List all available actions in a remote pack (e.g. dsh, dsh1)")
    args = parser.parse_args()

    if args.list_pack:
        actions = list_remote_actions(args.list_pack)
        print(f"Available actions in pack '{args.list_pack}' ({len(actions)}):")
        for a in actions:
            print(f"  - {a}")
        return

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Fetch avatar
    avatar_out = out_dir / "avatar.webp"
    if args.force or not avatar_out.exists():
        try:
            avatar_out.write_bytes(http_get_bytes(f"{RAW_BASE}/{args.avatar_pack}/avatar.webp"))
            print(f"[OK] avatar.webp ({avatar_out.stat().st_size // 1024} KB)")
        except Exception as exc:
            print(f"[WARN] avatar.webp fetch failed: {exc}")

    # Merge existing manifest if updating incrementally
    manifest_path = out_dir / "manifest.json"
    manifest: dict = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    queue: list[tuple[str, str, str]] = [] if args.only_custom else list(DEFAULT_ACTIONS)
    for spec in args.add:
        parts = spec.split(":", 2)
        if len(parts) != 3:
            raise SystemExit(f"Invalid --add '{spec}', expected 'slug:pack:action_name'")
        queue.append((parts[0], parts[1], parts[2]))

    for slug, pack, name in queue:
        enc = urllib.parse.quote(name)
        webp_out = out_dir / f"{slug}.webp"
        json_out = out_dir / f"{slug}.json"
        try:
            if args.force or not webp_out.exists():
                webp_out.write_bytes(http_get_bytes(f"{RAW_BASE}/{pack}/spritesheet/{enc}.webp"))
            if args.force or not json_out.exists():
                json_out.write_bytes(http_get_bytes(f"{RAW_BASE}/{pack}/spritesheet/{enc}.json"))
            raw_meta = json.loads(json_out.read_text(encoding="utf-8"))
            entry = normalize_meta(raw_meta, pack, slug, name, args.rel_prefix)
            manifest[slug] = entry
            print(
                f"[OK] {slug:12s} ({pack}/{name}) -> {webp_out.stat().st_size // 1024:>4} KB | "
                f"{entry['columns']}x{entry['rows']} ({entry['frameCount']}f @ {entry['fps']}fps)"
            )
        except Exception as exc:
            print(f"[ERR] {slug} ({pack}/{name}): {exc}")

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved manifest with {len(manifest)} actions -> {manifest_path}")


if __name__ == "__main__":
    main()
