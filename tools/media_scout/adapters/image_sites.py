#!/usr/bin/env python3
"""
Image / Transparent PNG / GIF site adapters for media-scout (AGPL-3.0):
  1. cleanpng   (Transparent PNGs — Personal/Non-Commercial only)
  2. pngimg     (Transparent PNGs — Direct full-res PNG URLs, CC BY-NC 4.0)
  3. soogif     (Chinese GIFs — Direct .gif URLs)
  4. weshine    (闪萌 WeShine GIFs — SPA search URL + optional WESHINE_COOKIE)
"""
from __future__ import annotations

import re
import urllib.parse

from env_loader import is_configured
from adapters.base import SearchItem, SiteResult, http_get


def _slug_title(s: str) -> str:
    s = re.sub(r"-[a-z0-9]{5,8}$", "", s.strip("/"))
    s = re.sub(r"^png-", "", s)
    return s.replace("-", " ").replace("_", " ").strip().capitalize()


def search_cleanpng(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    slug_q = urllib.parse.quote(query.strip().lower().replace(" ", "-"))
    search_url = f"https://www.cleanpng.com/free/{slug_q}.html"
    _st, body, err = http_get(search_url, cfg, cookie_key="CLEANPNG_COOKIE")
    if err or not body:
        return SiteResult("cleanpng", "image", query, "needs_cookie" if "403" in err else "error",
                          search_url, note=f"访问失败 ({err})，可配置 CLEANPNG_COOKIE 或用英文关键词")

    links = list(dict.fromkeys(re.findall(r'href="(/png-[^"]+/)"', body)))
    thumbs = re.findall(r'(https://icon2\.cleanpng\.com/[^\s"\'<>]+\.(?:webp|png))', body)

    items: list[SearchItem] = []
    for idx, rel in enumerate(links[:limit]):
        thumb = thumbs[idx] if idx < len(thumbs) else ""
        items.append(
            SearchItem(
                site="cleanpng",
                media_type="image",
                title=_slug_title(rel.strip("/")),
                url=f"https://www.cleanpng.com{rel}",
                direct_url=thumb,
                thumbnail=thumb,
            )
        )
    return SiteResult(
        "cleanpng", "image", query, "ok" if items else "search_url_only", search_url, items,
        note="" if items else "CleanPNG 建议使用英文关键词（如 coffee / brain / arrow）",
    )


def search_pngimg(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://pngimg.com/search_image/?search_image={urllib.parse.quote(query)}"
    _st, body, err = http_get(search_url, cfg)
    if err or not body:
        return SiteResult("pngimg", "image", query, "error", search_url, note=f"访问失败 ({err})")

    pngs = list(dict.fromkeys(re.findall(r'(https?://pngimg\.com/uploads/[^\s"\'<>]+\.png)', body)))
    items: list[SearchItem] = []
    for thumb in pngs[:limit]:
        # Upgrade /small/ thumbnail URL to full-resolution PNG URL
        full_png = thumb.replace("/small/", "/")
        fname = full_png.rsplit("/", 1)[-1].replace(".png", "")
        items.append(
            SearchItem(
                site="pngimg",
                media_type="image",
                title=fname.replace("_", " "),
                url=full_png,
                direct_url=full_png,
                thumbnail=thumb,
            )
        )
    return SiteResult(
        "pngimg", "image", query, "ok" if items else "search_url_only", search_url, items,
        note="" if items else "PNGImg 建议使用英文单词关键词（如 coffee / laptop / dollar）",
    )


def search_soogif(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://www.soogif.com/search/{urllib.parse.quote(query)}"
    _st, body, err = http_get(search_url, cfg, cookie_key="SOOGIF_COOKIE")
    if err or not body:
        return SiteResult("soogif", "image", query, "error", search_url, note=f"访问失败 ({err})")

    # Extract clean .gif URLs (skip _jpg static posters)
    raw_gifs = re.findall(r'(https?://img\.soogif\.com/[A-Za-z0-9_-]+\.gif)(?!_)', body)
    gifs = list(dict.fromkeys(raw_gifs))
    items: list[SearchItem] = []
    for idx, gif_url in enumerate(gifs[:limit], 1):
        https_gif = gif_url.replace("http://", "https://", 1)
        items.append(
            SearchItem(
                site="soogif",
                media_type="image",
                title=f"{query} 动图 #{idx}",
                url=https_gif,
                direct_url=https_gif,
                thumbnail=f"{https_gif}_jpg",
            )
        )
    return SiteResult("soogif", "image", query, "ok" if items else "search_url_only", search_url, items)


def search_weshine(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://www.weshineapp.com/search?q={urllib.parse.quote(query)}"
    if is_configured(cfg.get("WESHINE_COOKIE")):
        _st, body, err = http_get(search_url, cfg, cookie_key="WESHINE_COOKIE")
        if not err and body:
            gifs = list(dict.fromkeys(re.findall(r'(https?://(?:dl|img)\.weshineapp\.com/gif/[^\s"\'<>]+\.(?:gif|webp))', body)))
            if gifs:
                items = [
                    SearchItem(
                        site="weshine",
                        media_type="image",
                        title=f"闪萌 {query} #{i}",
                        url=u,
                        direct_url=u,
                        thumbnail=u,
                    )
                    for i, u in enumerate(gifs[:limit], 1)
                ]
                return SiteResult("weshine", "image", query, "ok", search_url, items)

    return SiteResult(
        "weshine", "image", query, "search_url_only", search_url,
        note="闪萌搜索页为前端动态渲染（SPA），可配置 WESHINE_COOKIE 或直接打开 search_url 挑图",
    )
