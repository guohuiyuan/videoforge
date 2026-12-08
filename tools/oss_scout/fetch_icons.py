#!/usr/bin/env python3
"""
VideoForge · cap-oss-scout · Real Product Icon Fetcher
Batch-downloads official product icons for every `mainRank` and `appendixPages` item
in `ranked_data.json` (checks common GitHub repo icon paths, falls back to GitHub
owner avatar PNG, or custom `iconUrl` override), saves into `public/icons/<topic>/`,
and writes relative `icon` staticFile paths back into `ranked_data.json`.

Usage:
  python tools/oss_scout/fetch_icons.py --data work/snipaste/ranked_data.json --out-dir public/icons/snipaste --rel-prefix icons/snipaste
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VideoForge-IconFetcher/1.0"

COMMON_REPO_ICON_PATHS = [
    "assets/icon.png",
    "public/logo.png",
    "assets/logo.png",
    "logo.png",
]


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", name.lower()).strip("_")
    return s or "item"


def download_image(url: str, dest: Path, timeout: float = 5.0) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            raw = resp.read()
            if len(raw) < 400:
                return False
            # Reject HTML error pages masquerading as images
            if "text/html" in ctype or raw[:15].lstrip().startswith(b"<!DOCTYPE"):
                return False
            dest.write_bytes(raw)
            return True
    except Exception:
        return False


def fetch_for_repo(repo: str, dest: Path, custom_url: str = "") -> bool:
    if custom_url and download_image(custom_url, dest, timeout=6.0):
        return True
    if "/" not in repo:
        return False
    owner = repo.split("/", 1)[0]
    for rel in COMMON_REPO_ICON_PATHS:
        if download_image(f"https://raw.githubusercontent.com/{repo}/main/{rel}", dest, timeout=3.5):
            return True
    # Reliable owner avatar fallback (clean square PNG)
    return download_image(f"https://github.com/{owner}.png?size=256", dest, timeout=8.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch real product icons for ranked_data.json")
    parser.add_argument("--data", required=True, help="Path to ranked_data.json")
    parser.add_argument("--out-dir", required=True, help="Output icon directory under public/")
    parser.add_argument("--rel-prefix", required=True, help="Relative staticFile prefix (e.g. icons/snipaste)")
    parser.add_argument("--force", action="store_true", help="Re-download existing icons")
    args = parser.parse_args()

    data_path = Path(args.data)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = args.rel_prefix.rstrip("/")

    for item in data.get("mainRank", []):
        fname = f"rank_{item['rank']:02d}_{slugify(item.get('id') or item['name'])}.png"
        dest = out_dir / fname
        if not args.force and dest.exists() and dest.stat().st_size > 400:
            item["icon"] = f"{prefix}/{fname}"
            continue
        ok = fetch_for_repo(item.get("repo", ""), dest, item.get("iconUrl", ""))
        if ok:
            item["icon"] = f"{prefix}/{fname}"
            print(f"[OK] Main #{item['rank']:02d} {item['name']:16s} -> {dest.name} ({dest.stat().st_size // 1024} KB)")
        else:
            print(f"[MISS] Main #{item['rank']:02d} {item['name']}")

    for p_idx, page in enumerate(data.get("appendixPages", []), 1):
        for i_idx, ap in enumerate(page.get("items", []), 1):
            fname = f"app_{p_idx}_{i_idx}_{slugify(ap['name'])}.png"
            dest = out_dir / fname
            if not args.force and dest.exists() and dest.stat().st_size > 400:
                ap["icon"] = f"{prefix}/{fname}"
                continue
            ok = fetch_for_repo(ap.get("repo", ""), dest, ap.get("iconUrl", ""))
            if ok:
                ap["icon"] = f"{prefix}/{fname}"
                print(f"[OK] App {p_idx}.{i_idx} {ap['name']:16s} -> {dest.name} ({dest.stat().st_size // 1024} KB)")
            else:
                print(f"[MISS] App {p_idx}.{i_idx} {ap['name']} (will render built-in vector fallback)")

    data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated icon paths in {data_path}")


if __name__ == "__main__":
    main()
