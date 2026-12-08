#!/usr/bin/env python3
"""
Sound Effect (SFX) site adapters for media-scout (AGPL-3.0):
  1. mixkit_sfx   (Direct MP3 preview URLs + titles, Mixkit Free License)
  2. pixabay_sfx  (Pixabay Sound Effects search URL + optional PIXABAY_COOKIE)
"""
from __future__ import annotations

import html
import re
import urllib.parse

from env_loader import is_configured
from adapters.base import SearchItem, SiteResult, http_get


def search_mixkit_sfx(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    slug_q = urllib.parse.quote(query.strip().lower().replace(" ", "-"))
    search_url = f"https://mixkit.co/free-sound-effects/{slug_q}/"
    _st, body, err = http_get(search_url, cfg, cookie_key="MIXKIT_COOKIE")
    if err or not body:
        return SiteResult("mixkit_sfx", "sfx", query, "error", search_url, note=f"访问失败 ({err})")

    # Extract each SFX card (title + mp3 preview URL)
    mp3s = list(dict.fromkeys(re.findall(r'(https://assets\.mixkit\.co/active_storage/sfx/\d+/\d+-preview\.mp3)', body)))
    titles = [html.unescape(t).strip() for t in re.findall(r'item-grid-card__title[^>]*>([^<]+)<', body)]

    items: list[SearchItem] = []
    for idx, mp3 in enumerate(mp3s[:limit]):
        title = titles[idx] if idx < len(titles) else f"Mixkit SFX #{idx + 1}"
        items.append(
            SearchItem(
                site="mixkit_sfx",
                media_type="sfx",
                title=title,
                url=search_url,
                direct_url=mp3,
            )
        )
    return SiteResult(
        "mixkit_sfx", "sfx", query, "ok" if items else "search_url_only", search_url, items,
        note="" if items else "Mixkit 音效建议使用英文关键词（如 whoosh / pop / click / chime / ding）",
    )


def search_pixabay_sfx(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://pixabay.com/sound-effects/search/{urllib.parse.quote(query)}/"
    if is_configured(cfg.get("PIXABAY_COOKIE")):
        _st, body, err = http_get(search_url, cfg, cookie_key="PIXABAY_COOKIE")
        if not err and body:
            mp3s = list(dict.fromkeys(re.findall(r'(https://cdn\.pixabay\.com/audio/[^\s"\'<>]+\.mp3)', body)))
            if mp3s:
                items = [
                    SearchItem(
                        site="pixabay_sfx",
                        media_type="sfx",
                        title=f"Pixabay SFX {query} #{i}",
                        url=search_url,
                        direct_url=u,
                    )
                    for i, u in enumerate(mp3s[:limit], 1)
                ]
                return SiteResult("pixabay_sfx", "sfx", query, "ok", search_url, items)

    return SiteResult(
        "pixabay_sfx", "sfx", query, "needs_cookie", search_url,
        note="Pixabay 音效暂未开放官方公共 REST API 且网页有防护；可优先用 mixkit_sfx，或配置 PIXABAY_COOKIE / 直接打开 search_url",
    )
