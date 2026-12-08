#!/usr/bin/env python3
"""
Shared data models and HTTP client for media-scout adapters (AGPL-3.0).
Respects site access controls: never bypasses CAPTCHAs or anti-bot challenges.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any

from licenses import LICENSES, license_dict

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@dataclass
class SearchItem:
    site: str
    media_type: str  # video | image | sfx
    title: str
    url: str  # Primary page URL (or direct URL) for user & captae
    direct_url: str = ""  # Direct MP4 / MP3 / PNG / GIF URL when available
    thumbnail: str = ""
    duration: str = ""
    author: str = ""
    resolution: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lic = LICENSES[self.site]
        d = asdict(self)
        d["captae_url"] = self.direct_url or self.url
        d["license"] = lic.license_name
        d["commercial_ok"] = lic.commercial_ok
        d["attribution_required"] = lic.attribution_required
        d["risk_badge"] = lic.risk_badge
        return d


@dataclass
class SiteResult:
    site: str
    media_type: str
    query: str
    status: str  # "ok" | "needs_api_key" | "needs_cookie" | "search_url_only" | "error"
    search_url: str
    items: list[SearchItem] = field(default_factory=list)
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "site": self.site,
            "display_name": LICENSES[self.site].display_name,
            "media_type": self.media_type,
            "query": self.query,
            "status": self.status,
            "search_url": self.search_url,
            "note": self.note,
            "license_info": license_dict(self.site),
            "count": len(self.items),
            "items": [it.to_dict() for it in self.items],
        }


def build_opener(cfg: dict[str, str]) -> urllib.request.OpenerDirector:
    proxies: dict[str, str] = {}
    if cfg.get("HTTP_PROXY"):
        proxies["http"] = cfg["HTTP_PROXY"]
    if cfg.get("HTTPS_PROXY"):
        proxies["https"] = cfg["HTTPS_PROXY"]
    if proxies:
        return urllib.request.build_opener(urllib.request.ProxyHandler(proxies))
    return urllib.request.build_opener()


def http_get(
    url: str,
    cfg: dict[str, str],
    *,
    cookie_key: str | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 12.0,
    max_bytes: int = 1_500_000,
) -> tuple[int, str, str]:
    """Perform a standard HTTP GET with optional Cookie from .env and optional proxy.
    Returns (status_code, body_text, error_message).
    """
    hdrs = {
        "User-Agent": DEFAULT_UA,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    if headers:
        hdrs.update(headers)
    if cookie_key and cfg.get(cookie_key):
        hdrs["Cookie"] = cfg[cookie_key]

    opener = build_opener(cfg)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(max_bytes)
            text = raw.decode("utf-8", errors="ignore")
            low = text[:4000].lower()
            if "cf-turnstile" in low or "just a moment" in low or "verify you are human" in low:
                return 403, "", "anti_bot_challenge"
            return resp.status, text, ""
    except urllib.error.HTTPError as e:
        return e.code, "", f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return 0, "", str(e)


def http_get_json(
    url: str,
    cfg: dict[str, str],
    *,
    cookie_key: str | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 12.0,
) -> tuple[int, Any, str]:
    status, text, err = http_get(url, cfg, cookie_key=cookie_key, headers=headers, timeout=timeout)
    if err or not text:
        return status, None, err or "empty_response"
    try:
        return status, json.loads(text), ""
    except json.JSONDecodeError as e:
        return status, None, f"json_decode_error: {e}"
