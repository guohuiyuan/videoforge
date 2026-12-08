#!/usr/bin/env python3
"""Unified 12-site adapter registry and concurrent fan-out dispatcher."""
from __future__ import annotations

import concurrent.futures
from typing import Callable

from licenses import LICENSES
from adapters.base import SiteResult
from adapters.image_sites import search_cleanpng, search_pngimg, search_soogif, search_weshine
from adapters.sfx_sites import search_mixkit_sfx, search_pixabay_sfx
from adapters.video_sites import (
    search_33_agilestudio,
    search_bilibili,
    search_mixkit_video,
    search_pexels_video,
    search_pixabay_video,
    search_youtube,
)

AdapterFn = Callable[[str, int, dict[str, str]], SiteResult]

ADAPTERS: dict[str, AdapterFn] = {
    # Videos (6)
    "33_agilestudio": search_33_agilestudio,
    "pixabay_video": search_pixabay_video,
    "pexels_video": search_pexels_video,
    "mixkit_video": search_mixkit_video,
    "bilibili": search_bilibili,
    "youtube": search_youtube,
    # Images (4)
    "cleanpng": search_cleanpng,
    "pngimg": search_pngimg,
    "soogif": search_soogif,
    "weshine": search_weshine,
    # SFX (2)
    "pixabay_sfx": search_pixabay_sfx,
    "mixkit_sfx": search_mixkit_sfx,
}


def select_sites(
    media_type: str = "all",
    sites: list[str] | None = None,
    commercial_only: bool = False,
) -> list[str]:
    if sites:
        chosen = [s.strip() for s in sites if s.strip() in ADAPTERS]
    elif media_type == "all":
        chosen = list(ADAPTERS.keys())
    else:
        chosen = [sid for sid, lic in LICENSES.items() if lic.media_type == media_type]

    if commercial_only:
        chosen = [sid for sid in chosen if LICENSES[sid].commercial_ok]
    return chosen


def run_search(
    query: str,
    *,
    media_type: str = "all",
    sites: list[str] | None = None,
    limit: int = 5,
    commercial_only: bool = False,
    cfg: dict[str, str],
) -> list[SiteResult]:
    targets = select_sites(media_type=media_type, sites=sites, commercial_only=commercial_only)
    if not targets:
        return []

    results_by_site: dict[str, SiteResult] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(targets))) as pool:
        futs = {pool.submit(ADAPTERS[sid], query, limit, cfg): sid for sid in targets}
        for fut in concurrent.futures.as_completed(futs):
            sid = futs[fut]
            try:
                results_by_site[sid] = fut.result()
            except Exception as e:
                lic = LICENSES[sid]
                results_by_site[sid] = SiteResult(sid, lic.media_type, query, "error", lic.homepage, note=str(e))

    return [results_by_site[sid] for sid in targets]
