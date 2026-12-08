#!/usr/bin/env python3
"""
Video site adapters for media-scout (AGPL-3.0):
  1. bilibili        (Public Search API + optional BILIBILI_COOKIE)
  2. youtube         (YouTube Data API v3 when YOUTUBE_API_KEY set, else ytInitialData HTML)
  3. mixkit_video    (Direct 1080p MP4 + page URLs from Mixkit)
  4. pexels_video    (Official Pexels API when PEXELS_API_KEY set, else Pexels HTML fallback)
  5. pixabay_video   (Official Pixabay Video API via PIXABAY_API_KEY, else clean search URL)
  6. 33_agilestudio  (33台词 via AGILESTUDIO_COOKIE / clean direct search URL)
"""
from __future__ import annotations

import html
import json
import re
import urllib.parse

from env_loader import is_configured
from adapters.base import SearchItem, SiteResult, http_get, http_get_json


def _strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _slug_to_title(slug: str) -> str:
    s = re.sub(r"-\d+$", "", slug.strip("/"))
    return s.replace("-", " ").strip().capitalize()


def search_bilibili(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://search.bilibili.com/all?keyword={urllib.parse.quote(query)}"
    api_url = (
        "https://api.bilibili.com/x/web-interface/search/type"
        f"?search_type=video&keyword={urllib.parse.quote(query)}&page=1&page_size={min(20, max(5, limit))}"
    )
    headers = {"Referer": "https://search.bilibili.com/"}
    if not is_configured(cfg.get("BILIBILI_COOKIE")):
        # Standard guest buvid3 avoids empty-cookie 412 on public search
        headers["Cookie"] = "buvid3=00000000-0000-4000-8000-000000000000infoc"
    status, data, err = http_get_json(api_url, cfg, cookie_key="BILIBILI_COOKIE", headers=headers)
    if err or not isinstance(data, dict):
        return SiteResult("bilibili", "video", query, "needs_cookie", search_url, note=f"请求受限 ({err})，可在 .env 配置 BILIBILI_COOKIE")
    if data.get("code") != 0:
        return SiteResult("bilibili", "video", query, "needs_cookie", search_url, note=f"B站返回 code={data.get('code')} ({data.get('message')})，建议配置 BILIBILI_COOKIE")

    rows = (data.get("data") or {}).get("result") or []
    items: list[SearchItem] = []
    for r in rows[:limit]:
        bvid = r.get("bvid") or ""
        if not bvid:
            continue
        pic = r.get("pic") or ""
        if pic.startswith("//"):
            pic = "https:" + pic
        items.append(
            SearchItem(
                site="bilibili",
                media_type="video",
                title=_strip_tags(r.get("title", "")),
                url=f"https://www.bilibili.com/video/{bvid}",
                thumbnail=pic,
                duration=str(r.get("duration") or ""),
                author=str(r.get("author") or ""),
                extra={"bvid": bvid, "play": r.get("play", 0)},
            )
        )
    return SiteResult("bilibili", "video", query, "ok", search_url, items)


def search_youtube(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    api_key = cfg.get("YOUTUBE_API_KEY", "")
    if is_configured(api_key):
        api_url = (
            "https://www.googleapis.com/youtube/v3/search"
            f"?part=snippet&type=video&maxResults={min(20, limit)}&q={urllib.parse.quote(query)}&key={urllib.parse.quote(api_key)}"
        )
        _st, data, err = http_get_json(api_url, cfg)
        if not err and isinstance(data, dict) and data.get("items"):
            items = []
            for it in data["items"][:limit]:
                vid = (it.get("id") or {}).get("videoId")
                sn = it.get("snippet") or {}
                if not vid:
                    continue
                thumb = ((sn.get("thumbnails") or {}).get("high") or {}).get("url", "")
                items.append(
                    SearchItem(
                        site="youtube",
                        media_type="video",
                        title=html.unescape(sn.get("title", "")),
                        url=f"https://www.youtube.com/watch?v={vid}",
                        thumbnail=thumb,
                        author=sn.get("channelTitle", ""),
                    )
                )
            return SiteResult("youtube", "video", query, "ok", search_url, items, note="YouTube Data API v3")

    _st, body, err = http_get(search_url, cfg, cookie_key="YOUTUBE_COOKIE", max_bytes=1_800_000)
    if err or not body:
        return SiteResult("youtube", "video", query, "error", search_url, note=f"访问失败 ({err})，可配置 YOUTUBE_COOKIE 或 HTTPS_PROXY")

    m = re.search(r"var ytInitialData = (\{.*?\});</script>", body)
    if not m:
        return SiteResult("youtube", "video", query, "search_url_only", search_url, note="未提取到 ytInitialData，可配 YOUTUBE_API_KEY 或直接打开链接")

    raw_json = m.group(1)
    # Extract videoRenderer blocks robustly
    items: list[SearchItem] = []
    seen: set[str] = set()
    try:
        parsed = json.loads(raw_json)
        sections = (
            parsed.get("contents", {})
            .get("twoColumnSearchResultsRenderer", {})
            .get("primaryContents", {})
            .get("sectionListRenderer", {})
            .get("contents", [])
        )
        for sec in sections:
            for item in sec.get("itemSectionRenderer", {}).get("contents", []):
                vr = item.get("videoRenderer")
                if not vr:
                    continue
                vid = vr.get("videoId")
                if not vid or vid in seen:
                    continue
                seen.add(vid)
                runs = (vr.get("title") or {}).get("runs") or []
                title = "".join(r.get("text", "") for r in runs) or vid
                dur = (vr.get("lengthText") or {}).get("simpleText", "")
                author_runs = (vr.get("ownerText") or {}).get("runs") or []
                author = author_runs[0].get("text", "") if author_runs else ""
                thumbs = (vr.get("thumbnail") or {}).get("thumbnails") or []
                thumb = thumbs[-1].get("url", "") if thumbs else f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
                items.append(
                    SearchItem(
                        site="youtube",
                        media_type="video",
                        title=title,
                        url=f"https://www.youtube.com/watch?v={vid}",
                        thumbnail=thumb,
                        duration=dur,
                        author=author,
                    )
                )
                if len(items) >= limit:
                    break
            if len(items) >= limit:
                break
    except Exception:
        for vid, title in re.findall(r'"videoRenderer":\{"videoId":"([a-zA-Z0-9_-]{11})".*?"title":\{"runs":\[\{"text":"([^"]+)"\}', raw_json):
            if vid in seen:
                continue
            seen.add(vid)
            items.append(
                SearchItem(
                    site="youtube",
                    media_type="video",
                    title=title.encode("utf-8").decode("unicode_escape", errors="ignore"),
                    url=f"https://www.youtube.com/watch?v={vid}",
                    thumbnail=f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                )
            )
            if len(items) >= limit:
                break

    return SiteResult("youtube", "video", query, "ok" if items else "search_url_only", search_url, items)


def search_mixkit_video(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    slug_q = urllib.parse.quote(query.strip().lower().replace(" ", "-"))
    search_url = f"https://mixkit.co/free-stock-video/{slug_q}/"
    _st, body, err = http_get(search_url, cfg, cookie_key="MIXKIT_COOKIE")
    if err or not body:
        return SiteResult("mixkit_video", "video", query, "error", search_url, note=f"访问失败 ({err})")

    # Pair page links with matching video ID -> direct 1080p MP4 URL
    links = list(dict.fromkeys(re.findall(r'href="(/free-stock-video/[^"]+?-(\d+)/)"', body)))
    mp4s = re.findall(r'(https://assets\.mixkit\.co/videos/(\d+)/\2-(?:1080|720|360)\.mp4)', body)
    mp4_by_id: dict[str, str] = {}
    for full_mp4, vid_id in mp4s:
        if vid_id not in mp4_by_id or "-1080.mp4" in full_mp4:
            mp4_by_id[vid_id] = full_mp4

    items: list[SearchItem] = []
    seen_ids: set[str] = set()
    for rel_path, vid_id in links:
        if vid_id in seen_ids:
            continue
        seen_ids.add(vid_id)
        slug = rel_path.rstrip("/").split("/")[-1]
        direct = mp4_by_id.get(vid_id, f"https://assets.mixkit.co/videos/{vid_id}/{vid_id}-1080.mp4")
        items.append(
            SearchItem(
                site="mixkit_video",
                media_type="video",
                title=_slug_to_title(slug),
                url=f"https://mixkit.co{rel_path}",
                direct_url=direct,
                resolution="1080p",
            )
        )
        if len(items) >= limit:
            break

    return SiteResult("mixkit_video", "video", query, "ok" if items else "search_url_only", search_url, items,
                      note="" if items else "建议使用英文关键词搜索 Mixkit（如 coffee / office / brain）")


def search_pexels_video(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://www.pexels.com/search/videos/{urllib.parse.quote(query)}/"
    api_key = cfg.get("PEXELS_API_KEY", "")
    if is_configured(api_key):
        api_url = f"https://api.pexels.com/videos/search?query={urllib.parse.quote(query)}&per_page={min(30, limit)}"
        _st, data, err = http_get_json(api_url, cfg, headers={"Authorization": api_key})
        if not err and isinstance(data, dict) and data.get("videos") is not None:
            items = []
            for v in data["videos"][:limit]:
                files = sorted(
                    v.get("video_files") or [],
                    key=lambda x: (x.get("width") or 0),
                    reverse=True,
                )
                hd = next((f for f in files if (f.get("width") or 0) <= 1920), files[0] if files else {})
                w, h = hd.get("width") or v.get("width") or 0, hd.get("height") or v.get("height") or 0
                items.append(
                    SearchItem(
                        site="pexels_video",
                        media_type="video",
                        title=_slug_to_title(urllib.parse.urlparse(v.get("url", "")).path.split("/")[-2] if v.get("url") else f"Pexels {v.get('id')}"),
                        url=v.get("url", ""),
                        direct_url=hd.get("link", ""),
                        thumbnail=v.get("image", ""),
                        duration=f"{v.get('duration', 0)}s",
                        author=(v.get("user") or {}).get("name", ""),
                        resolution=f"{w}x{h}" if w and h else "",
                    )
                )
            return SiteResult("pexels_video", "video", query, "ok", search_url, items, note="Pexels Official API (直链 MP4)")

    # Clean HTML fallback (returns real Pexels video page URLs usable by captae / browser)
    _st, body, err = http_get(search_url, cfg, cookie_key="PEXELS_COOKIE")
    if err or not body:
        return SiteResult("pexels_video", "video", query, "needs_api_key", search_url,
                          note=f"网页访问受限 ({err})；在 .env 配置免费 PEXELS_API_KEY 可直出高清 MP4 直链")

    rel_links = list(dict.fromkeys(re.findall(r'href="(/video/[^"]+?-\d+/)"', body)))
    items = []
    for rel in rel_links[:limit]:
        slug = rel.rstrip("/").split("/")[-1]
        items.append(
            SearchItem(
                site="pexels_video",
                media_type="video",
                title=_slug_to_title(slug),
                url=f"https://www.pexels.com{rel}",
            )
        )
    return SiteResult(
        "pexels_video", "video", query, "ok" if items else "needs_api_key", search_url, items,
        note="配置免费 PEXELS_API_KEY 可解锁高清 MP4 直链与时长/分辨率元数据" if items else "建议使用英文关键词或配置 PEXELS_API_KEY",
    )


def search_pixabay_video(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://pixabay.com/videos/search/{urllib.parse.quote(query)}/"
    api_key = cfg.get("PIXABAY_API_KEY", "")
    if is_configured(api_key):
        api_url = (
            "https://pixabay.com/api/videos/"
            f"?key={urllib.parse.quote(api_key)}&q={urllib.parse.quote(query)}&per_page={min(30, max(3, limit))}"
        )
        _st, data, err = http_get_json(api_url, cfg)
        if not err and isinstance(data, dict) and data.get("hits") is not None:
            items = []
            for h in data["hits"][:limit]:
                vids = h.get("videos") or {}
                best = vids.get("large") or vids.get("medium") or vids.get("small") or {}
                w, ht = best.get("width") or 0, best.get("height") or 0
                items.append(
                    SearchItem(
                        site="pixabay_video",
                        media_type="video",
                        title=h.get("tags") or f"Pixabay #{h.get('id')}",
                        url=h.get("pageURL", ""),
                        direct_url=best.get("url", ""),
                        thumbnail=best.get("thumbnail", ""),
                        duration=f"{h.get('duration', 0)}s",
                        author=h.get("user", ""),
                        resolution=f"{w}x{ht}" if w and ht else "",
                    )
                )
            return SiteResult("pixabay_video", "video", query, "ok", search_url, items, note="Pixabay Official API (直链 MP4)")
        return SiteResult("pixabay_video", "video", query, "error", search_url, note=f"Pixabay API 请求失败 ({err})")

    return SiteResult(
        "pixabay_video", "video", query, "needs_api_key", search_url,
        note="Pixabay 网页端拒绝无头脚本；请在 .env 填入免费 PIXABAY_API_KEY（https://pixabay.com/api/docs/）即可直出高清 MP4 直链",
    )


def search_33_agilestudio(query: str, limit: int, cfg: dict[str, str]) -> SiteResult:
    search_url = f"https://33.agilestudio.cn/?keyword={urllib.parse.quote(query)}"
    cookie = cfg.get("AGILESTUDIO_COOKIE", "")
    if is_configured(cookie):
        api_url = (
            "https://fse-api.agilestudio.cn/api/search"
            f"?keyword={urllib.parse.quote(query)}&page=1&limit={min(20, limit)}"
        )
        _st, data, err = http_get_json(
            api_url, cfg, cookie_key="AGILESTUDIO_COOKIE",
            headers={"Origin": "https://33.agilestudio.cn", "Referer": "https://33.agilestudio.cn/"},
        )
        if not err and isinstance(data, dict) and data.get("code") in (0, 200):
            raw_list = data.get("data") or []
            if isinstance(raw_list, dict):
                raw_list = raw_list.get("list") or raw_list.get("items") or raw_list.get("results") or []
            items: list[SearchItem] = []
            for r in raw_list[:limit]:
                title = r.get("title") or r.get("name") or r.get("subtitle") or query
                vid_url = r.get("videoUrl") or r.get("video_url") or r.get("url") or search_url
                items.append(
                    SearchItem(
                        site="33_agilestudio",
                        media_type="video",
                        title=str(title)[:80],
                        url=search_url,
                        direct_url=str(vid_url) if str(vid_url).startswith("http") else "",
                        thumbnail=str(r.get("cover") or r.get("thumbnail") or ""),
                        duration=str(r.get("duration") or ""),
                    )
                )
            if items:
                return SiteResult("33_agilestudio", "video", query, "ok", search_url, items)

    return SiteResult(
        "33_agilestudio", "video", query, "needs_cookie", search_url,
        note="33台词接口需要站点签名/登录态：请在 .env 配置 AGILESTUDIO_COOKIE，或直接打开 search_url 挑台词片段交给 captae",
    )
