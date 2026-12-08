#!/usr/bin/env python3
"""
Unified .env / Cookie / API Key / Proxy loader for media-scout (AGPL-3.0).
Zero external dependencies — pure Python standard library.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

ENV_SPECS: list[dict[str, str]] = [
    {"key": "PEXELS_API_KEY", "site": "pexels_video", "kind": "api_key", "desc": "Pexels 官方免费 API Key（返回 HD MP4 直链 + 时长/尺寸）"},
    {"key": "PIXABAY_API_KEY", "site": "pixabay_video, pixabay_sfx", "kind": "api_key", "desc": "Pixabay 官方免费 API Key（解锁 Pixabay 视频与音效搜索）"},
    {"key": "YOUTUBE_API_KEY", "site": "youtube", "kind": "api_key", "desc": "可选：YouTube Data API v3 Key（不配也能用网页检索）"},
    {"key": "YOUTUBE_COOKIE", "site": "youtube", "kind": "cookie", "desc": "可选：YouTube 浏览器 Cookie（跳过地区同意页/支持登录态检索）"},
    {"key": "PEXELS_COOKIE", "site": "pexels_video", "kind": "cookie", "desc": "可选：Pexels 浏览器 Cookie（网页检索兜底用）"},
    {"key": "BILIBILI_COOKIE", "site": "bilibili", "kind": "cookie", "desc": "可选：B站 Cookie（含 SESSDATA/buvid3，降低风控）"},
    {"key": "AGILESTUDIO_COOKIE", "site": "33_agilestudio", "kind": "cookie", "desc": "33台词（33.agilestudio.cn）登录 Cookie"},
    {"key": "PIXABAY_COOKIE", "site": "pixabay_video, pixabay_sfx", "kind": "cookie", "desc": "可选：Pixabay 浏览器 Cookie"},
    {"key": "MIXKIT_COOKIE", "site": "mixkit_video, mixkit_sfx", "kind": "cookie", "desc": "可选：Mixkit 浏览器 Cookie"},
    {"key": "CLEANPNG_COOKIE", "site": "cleanpng", "kind": "cookie", "desc": "可选：CleanPNG 浏览器 Cookie"},
    {"key": "SOOGIF_COOKIE", "site": "soogif", "kind": "cookie", "desc": "可选：SOOGIF 浏览器 Cookie"},
    {"key": "WESHINE_COOKIE", "site": "weshine", "kind": "cookie", "desc": "可选：闪萌 WeShine 浏览器 Cookie"},
    {"key": "HTTP_PROXY", "site": "global", "kind": "proxy", "desc": "可选：HTTP 代理地址（如 http://127.0.0.1:7890）"},
    {"key": "HTTPS_PROXY", "site": "global", "kind": "proxy", "desc": "可选：HTTPS 代理地址（如 http://127.0.0.1:7890）"},
]

PLACEHOLDER_MARKERS = ("your_", "xxxx", "paste_", "replace_", "<")


def is_configured(val: str | None) -> bool:
    if not val:
        return False
    low = val.strip().lower()
    if not low:
        return False
    return not any(m in low for m in PLACEHOLDER_MARKERS)


def parse_env_file(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        if k:
            data[k] = v
    return data


def load_config(env_path: Path | None = None) -> dict[str, str]:
    """Priority: explicit env_path > process env > cwd/.env > repo/.env > ~/.config/media-scout/.env."""
    merged: dict[str, str] = {}
    candidates = [
        Path.home() / ".config" / "media-scout" / ".env",
        ROOT_DIR / ".env",
        Path(__file__).resolve().parent / ".env",
        Path.cwd() / ".env",
    ]
    for p in candidates:
        merged.update(parse_env_file(p))
    for spec in ENV_SPECS:
        k = spec["key"]
        if k in os.environ and os.environ[k].strip():
            merged[k] = os.environ[k].strip()
    if env_path:
        merged.update(parse_env_file(env_path))
    return merged


def mask_secret(val: str) -> str:
    v = val.strip()
    if len(v) <= 8:
        return "***"
    return f"{v[:4]}...{v[-4:]} (len={len(v)})"
