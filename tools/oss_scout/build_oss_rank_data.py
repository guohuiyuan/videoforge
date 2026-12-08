#!/usr/bin/env python3
"""
VideoForge · cap-oss-scout · One-Command GitHub Repo List -> Complete `vf-oss-rank` Dataset
============================================================================================
Give this script a list of GitHub repositories (TXT / JSON / CLI `--repos`) and it
programmatically collects ALL data needed to produce a 《大肥鱼开源榜》(`vf-oss-rank`) video:

  1. GitHub live metadata (Stars, Forks, Language, License, Description, Topics)
     with automatic HTML fallback when unauthenticated GitHub REST API is rate-limited
  2. Rate-limit-free latest commit date (`updatedAt`, YYYY-MM-DD) via `commits.atom`
  3. Automatic Bilibili dedicated single-project video search powered by
     `guohuiyuan/media-scout` (`search_bilibili`) + Bilibili `order=click` cross-check,
     filtering out multi-software roundups to pick the highest-view dedicated video
  4. Full Bilibili live stats (`view`, `like`, `coin`, `favorite`, `reply`, `share`,
     `danmaku`, `duration`, `author`, `pubDate`)
  5. Transparent dual-dimension scoring formula + single-dim sub-ranks + multipliers:
       corrG     = min(1, (30000 + stars) / (2 * stars))
       githubPts = round((stars * 10 + forks * 25) * corrG)
       corrA     = min(1, (100000 + view) / (2 * view))
       biliPts   = round(view*corrA + like*10 + coin*20 + fav*20 + reply*30 + share*20 + danmaku*10)
       totalPts  = githubPts + biliPts
  6. Automatic Main Rank vs OSS Appendix (4 items/page) split + optional closed-source page
  7. Optional seed Bilibili comment mining (`--seed-bvid`) for OP Origin comment wall
  8. Automatic real product icon downloading (`--icons-dir`)
  9. Outputs:
       - `ranked_data.json`           (directly consumed by Remotion `OssRankVideoShell`)
       - `captae_download_queue.json` (ready for `captae` MCP `download` & `share_video`)
       - `score_report.md`            (human-readable transparent score breakdown)

Usage:
  python tools/oss_scout/build_oss_rank_data.py `
    --repos "ShareX/ShareX,hiroi-sora/Umi-OCR,flameshot-org/flameshot,sw33tLie/macshot" `
    --domain "截图" `
    --issue "#01" `
    --subtitle "Snipaste 开源替代品专场" `
    --out-dir work/demo_rank `
    --icons-dir public/icons/demo_rank `
    --icons-prefix icons/demo_rank

  python tools/oss_scout/build_oss_rank_data.py `
    --repos-file work/music/repos.txt `
    --domain "开源音乐播放器" `
    --issue "#02" `
    --subtitle "桌面开源音乐播放器专场" `
    --seed-bvid BV1xxxxxxxxx `
    --out-dir work/music `
    --icons-dir public/icons/music `
    --icons-prefix icons/music
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# Reuse sibling helpers in tools/oss_scout/
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from bilibili_comments import fetch_comments, get_video_info, mine_mentions
from fetch_icons import fetch_for_repo, slugify
from scout_rank import compute_scores, fetch_bili_video, fetch_github_updated_atom, gh_headers, http_json

BILI_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

# Multi-software roundup/compilation keywords to exclude when finding dedicated single-project videos
ROUNDUP_EXCLUDE_RE = re.compile(
    r"(合集|盘点|大集合|汇总|推荐几款|推荐榜|排行榜|软件推荐|"
    r"(?<![0-9])[3-9]款(?:截图|开源|免费|必备|常用|效率|软件|神器|工具)(?!合体|合一)|"
    r"[三四五六七八九十两]款(?:截图|开源|免费|必备|常用|效率|软件|神器|工具)|"
    r"top\s*\d+|\bvs\b|横评|对比测评|装机必备)",
    re.IGNORECASE,
)


def locate_media_scout(explicit: str = "") -> Path | None:
    """Locate guohuiyuan/media-scout scripts directory (bundled tools/media_scout or external repo)."""
    repo_root = SCRIPT_DIR.parent.parent
    candidates: list[Path] = []
    if explicit:
        ep = Path(explicit)
        candidates += [ep / "scripts", ep]
    if os.environ.get("MEDIA_SCOUT_DIR"):
        ep = Path(os.environ["MEDIA_SCOUT_DIR"])
        candidates += [ep / "scripts", ep]
    # Prefer bundled tools/media_scout, or sibling ../media-scout/scripts
    candidates += [
        repo_root / "tools" / "media_scout",
        repo_root.parent / "media-scout" / "scripts",
    ]
    for c in candidates:
        if (c / "media_scout.py").exists():
            return c
    return None


def load_media_scout_env(ms_scripts_dir: Path | None) -> dict[str, str]:
    cfg: dict[str, str] = dict(os.environ)
    repo_root = SCRIPT_DIR.parent.parent
    if ms_scripts_dir and (ms_scripts_dir / "env_loader.py").exists():
        ms_s = str(ms_scripts_dir)
        if ms_s not in sys.path:
            sys.path.insert(0, ms_s)
        try:
            from env_loader import parse_env_file  # type: ignore

            # Load .env from sibling media-scout first, then bundled tools/media_scout/.env
            for env_candidate in [
                repo_root.parent / "media-scout" / ".env",
                ms_scripts_dir.parent / ".env",
                ms_scripts_dir / ".env",
            ]:
                if env_candidate.exists():
                    cfg.update(parse_env_file(env_candidate))
        except Exception:
            pass
    return cfg


def parse_repo_input_item(raw: str | dict) -> dict:
    """
    Accept:
      - "owner/repo"
      - "https://github.com/owner/repo"
      - "owner/repo | DisplayName | searchAlias1,searchAlias2 | BV1xxx | 来源标签"
      - {"repo": "owner/repo", "name": "...", "aliases": [...], "bvid": "...", "sourceTag": "..."}
    """
    if isinstance(raw, dict):
        repo = _clean_repo(raw.get("repo", ""))
        name = raw.get("name") or (repo.split("/", 1)[1] if "/" in repo else repo)
        return {
            "repo": repo,
            "name": name,
            "aliases": list(raw.get("aliases") or []),
            "bvid": (raw.get("bvid") or "").strip(),
            "sourceTag": raw.get("sourceTag") or "GitHub高星",
            "pitch": raw.get("pitch") or "",
            "detail": raw.get("detail") or "",
            "specs": raw.get("specs") or "",
            "features": list(raw.get("features") or []),
            "iconUrl": raw.get("iconUrl") or "",
        }

    line = raw.strip()
    parts = [p.strip() for p in line.split("|")]
    repo = _clean_repo(parts[0])
    default_name = repo.split("/", 1)[1] if "/" in repo else repo
    name = parts[1] if len(parts) > 1 and parts[1] else default_name
    aliases = [a.strip() for a in parts[2].split(",") if a.strip()] if len(parts) > 2 and parts[2] else []
    bvid = parts[3] if len(parts) > 3 and parts[3].startswith("BV") else ""
    source_tag = parts[4] if len(parts) > 4 and parts[4] else "GitHub高星"
    return {
        "repo": repo,
        "name": name,
        "aliases": aliases,
        "bvid": bvid,
        "sourceTag": source_tag,
        "pitch": "",
        "detail": "",
        "specs": "",
        "features": [],
        "iconUrl": "",
    }


def _clean_repo(s: str) -> str:
    s = s.strip().rstrip("/")
    m = re.search(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", s)
    if m:
        s = m.group(1)
    if s.endswith(".git"):
        s = s[:-4]
    return s


def _parse_human_count(text: str) -> int:
    s = text.strip().lower().replace(",", "")
    if s.endswith("k"):
        return int(round(float(s[:-1]) * 1000))
    if s.endswith("m"):
        return int(round(float(s[:-1]) * 1_000_000))
    return int(re.sub(r"[^0-9]", "", s) or 0)


def fetch_github_metadata_resilient(repo: str) -> dict:
    """Fetch GitHub repo metadata via API, falling back to public GitHub HTML if rate-limited."""
    info: dict = {
        "stars": 0,
        "forks": 0,
        "lang": "Multi",
        "license": "Open Source",
        "description": "",
        "topics": [],
        "updatedAt": "",
    }

    try:
        d = http_json(f"https://api.github.com/repos/{repo}", gh_headers(), timeout=14)
        lic = (d.get("license") or {}).get("spdx_id") or "Open Source"
        if lic == "NOASSERTION":
            lic = "Open Source"
        info.update(
            {
                "stars": int(d.get("stargazers_count", 0)),
                "forks": int(d.get("forks_count", 0)),
                "lang": d.get("language") or "Multi",
                "license": lic,
                "description": (d.get("description") or "").strip(),
                "topics": list(d.get("topics") or []),
            }
        )
    except Exception as api_err:
        # HTML fallback when GitHub REST API hits 60/hr unauthenticated limit
        print(f"  [GH-FALLBACK] API limited for {repo} ({api_err}), parsing GitHub HTML...")
        try:
            req = urllib.request.Request(f"https://github.com/{repo}", headers={"User-Agent": BILI_UA})
            page = urllib.request.urlopen(req, timeout=16).read().decode("utf-8", errors="replace")
            m_star = re.search(r'id="repo-stars-counter-star"[^>]*title="([0-9,]+)"', page) or re.search(
                r'id="repo-stars-counter-star"[^>]*>([^<]+)<', page
            )
            m_fork = re.search(r'id="repo-network-counter"[^>]*title="([0-9,]+)"', page) or re.search(
                r'id="repo-network-counter"[^>]*>([^<]+)<', page
            )
            m_desc = re.search(r'<meta name="description" content="([^"]+)"', page)
            m_lang = re.search(r'itemprop="programmingLanguage">([^<]+)<', page) or re.search(
                r'data-ga-click="Repository, language stats search click[^"]*"[\s\S]{0,300}?<span class="color-fg-default text-bold mr-1">([^<]+)<',
                page,
            )
            m_lic = re.search(r'([A-Za-z0-9.-]+)\s+license\s*</a>', page, re.IGNORECASE)
            if m_star:
                info["stars"] = _parse_human_count(m_star.group(1))
            if m_fork:
                info["forks"] = _parse_human_count(m_fork.group(1))
            if m_desc:
                desc = html.unescape(m_desc.group(1))
                desc = re.sub(r"\s*-\s*[^-]+$", "", desc).strip()
                info["description"] = desc
            if m_lang:
                info["lang"] = m_lang.group(1).strip()
            if m_lic:
                info["license"] = m_lic.group(1).strip()
        except Exception as html_err:
            print(f"  [WARN] GitHub HTML fallback also failed for {repo}: {html_err}")

    info["updatedAt"] = fetch_github_updated_atom(repo)
    return info


def _bili_search_raw(query: str, order: str, limit: int, cfg: dict[str, str], ms_dir: Path | None) -> list[dict]:
    """
    Search Bilibili videos via `guohuiyuan/media-scout` (when order=='totalrank' & media-scout found)
    and Bilibili public search API (for order=='click' highest-view verification), honoring BILIBILI_COOKIE.
    """
    items: list[dict] = []
    if order == "totalrank" and ms_dir and (ms_dir / "adapters" / "video_sites.py").exists():
        ms_scripts = str(ms_dir)
        if ms_scripts not in sys.path:
            sys.path.insert(0, ms_scripts)
        try:
            from adapters.video_sites import search_bilibili  # type: ignore

            res = search_bilibili(query, limit, cfg)
            for it in res.items:
                bvid = (it.extra or {}).get("bvid") or ""
                if bvid:
                    items.append(
                        {
                            "bvid": bvid,
                            "title": it.title,
                            "author": it.author,
                            "play": int((it.extra or {}).get("play") or 0),
                            "fav": int((it.extra or {}).get("favorites") or (it.extra or {}).get("fav") or 0),
                            "duration": it.duration,
                            "url": it.url,
                            "via": "media-scout",
                        }
                    )
            if items:
                return items
        except Exception as exc:
            print(f"  [WARN] media-scout adapter fallback ({exc})")

    # Direct Bilibili search (supports order=click for highest-view dedicated video!)
    api_url = (
        "https://api.bilibili.com/x/web-interface/search/type"
        f"?search_type=video&order={order}&keyword={urllib.parse.quote(query)}&page=1&page_size={min(20, max(8, limit))}"
    )
    cookie = cfg.get("BILIBILI_COOKIE") or "buvid3=00000000-0000-4000-8000-000000000000infoc"
    try:
        data = http_json(api_url, {"User-Agent": BILI_UA, "Referer": "https://search.bilibili.com/", "Cookie": cookie}, timeout=14)
        if data.get("code") == 0:
            for r in ((data.get("data") or {}).get("result") or [])[:limit]:
                bvid = r.get("bvid") or ""
                if not bvid:
                    continue
                items.append(
                    {
                        "bvid": bvid,
                        "title": html.unescape(re.sub(r"<[^>]+>", "", r.get("title") or "")).strip(),
                        "author": str(r.get("author") or ""),
                        "play": int(r.get("play") or 0),
                        "fav": int(r.get("favorites") or 0),
                        "duration": str(r.get("duration") or ""),
                        "url": f"https://www.bilibili.com/video/{bvid}",
                        "via": f"bili-search:{order}",
                    }
                )
    except Exception:
        pass
    return items


def _title_matches_project(title: str, names: list[str]) -> bool:
    tl = title.lower()
    tl_compact = re.sub(r"[-_\s]+", "", tl)
    for n in names:
        k = n.strip().lower()
        if not k or len(k) < 2:
            continue
        k_compact = re.sub(r"[-_\s]+", "", k)
        if re.fullmatch(r"[a-z0-9_\s-]+", k):
            if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", tl):
                return True
            # Match hyphen/space variants ('go-music-dl' <-> 'Go Music DL') without matching 'musicdl' inside 'gomusicdl'
            if len(k_compact) >= 5 and re.search(rf"(?<![a-z]){re.escape(k_compact)}(?![a-z])", tl_compact):
                return True
        else:
            if k in tl:
                return True
    return False


def find_best_dedicated_bili_video(
    entry: dict,
    domain: str,
    cfg: dict[str, str],
    ms_dir: Path | None,
    min_views: int = 100,
) -> dict | None:
    """Find the highest-view dedicated single-project Bilibili video for a GitHub project."""
    if entry.get("bvid"):
        try:
            v = fetch_bili_video(entry["bvid"], cookie=cfg.get("BILIBILI_COOKIE", ""))
            v["captae_url"] = f"https://www.bilibili.com/video/{v['bvid']}"
            return v
        except Exception as exc:
            print(f"  [WARN] Explicit BV {entry['bvid']} fetch failed: {exc}")

    repo_short = entry["repo"].split("/", 1)[-1]
    match_names = list(dict.fromkeys([entry["name"], repo_short, *entry.get("aliases", [])]))

    queries = []
    if domain:
        queries.append(f"{entry['name']} {domain}")
    queries.append(entry["name"])
    queries.append(f"{entry['name']} 开源")
    if repo_short.lower() != entry["name"].lower():
        queries.append(f"{repo_short} {domain}" if domain else repo_short)

    pool: dict[str, dict] = {}
    for q in queries[:3]:
        for order in ("totalrank", "click"):
            for cand in _bili_search_raw(q, order, 10, cfg, ms_dir):
                bvid = cand["bvid"]
                if bvid not in pool or cand["play"] > pool[bvid]["play"]:
                    pool[bvid] = cand
            time.sleep(0.22)

    # Filter strictly to dedicated single-project videos
    dedicated = []
    for c in pool.values():
        if c["play"] < min_views:
            continue
        if not _title_matches_project(c["title"], match_names):
            continue
        if ROUNDUP_EXCLUDE_RE.search(c["title"]):
            continue
        dedicated.append(c)

    if not dedicated:
        return None

    dedicated.sort(key=lambda x: -x["play"])
    best = dedicated[0]
    try:
        full = fetch_bili_video(best["bvid"], cookie=cfg.get("BILIBILI_COOKIE", ""))
        full["captae_url"] = f"https://www.bilibili.com/video/{full['bvid']}"
        full["matchedVia"] = best["via"]
        return full
    except Exception as exc:
        print(f"  [WARN] Bilibili view API failed for {best['bvid']}: {exc}")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="GitHub repo list -> complete vf-oss-rank dataset (powered by media-scout).")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--repos", help="Comma-separated GitHub repos (e.g. 'ShareX/ShareX,hiroi-sora/Umi-OCR')")
    group.add_argument("--repos-file", help="Path to TXT (one repo/line) or JSON list of repos")

    parser.add_argument("--domain", default="", help="Domain search hint for Bilibili matching (e.g. '截图', '音乐播放器')")
    parser.add_argument("--brand-title", default="大肥鱼开源榜", help="Brand title (default: 大肥鱼开源榜)")
    parser.add_argument("--issue", default="#01", help="Episode issue label (default: #01)")
    parser.add_argument("--subtitle", default="细分领域开源项目专场", help="Episode subtitle")
    parser.add_argument("--mission", default="在大造轮子时代，按领域统计出观众心目中最好的开源项目")
    parser.add_argument("--seed-bvid", default="", help="Optional seed Bilibili BV ID to mine OP Origin comments")
    parser.add_argument("--seed-repo", default="", help="Optional seed GitHub repo (owner/repo)")
    parser.add_argument("--closed-file", default="", help="Optional JSON file of closed-source benchmark items for final appendix page")
    parser.add_argument("--media-scout", default="", help="Path to local guohuiyuan/media-scout repo (auto-detected if omitted)")
    parser.add_argument("--min-views", type=int, default=100, help="Min Bilibili views to qualify for mainRank (default: 100)")
    parser.add_argument("--out-dir", required=True, help="Output work directory (writes ranked_data.json, captae_download_queue.json, score_report.md)")
    parser.add_argument("--icons-dir", default="", help="Optional public/icons/<topic> directory to batch-fetch product icons")
    parser.add_argument("--icons-prefix", default="", help="Relative staticFile prefix for icons (e.g. icons/music)")
    parser.add_argument("--clips-prefix", default="clips", help="Relative staticFile prefix for clips (e.g. clips/music)")
    args = parser.parse_args()

    ms_dir = locate_media_scout(args.media_scout)
    cfg = load_media_scout_env(ms_dir)
    print(f"[SCOUT] media-scout = {ms_dir if ms_dir else 'not found locally (using built-in fallback)'}")

    # Load repo entries
    raw_entries: list = []
    if args.repos:
        raw_entries = [x.strip() for x in args.repos.split(",") if x.strip()]
    else:
        p = Path(args.repos_file)
        text = p.read_text(encoding="utf-8-sig").strip()
        if p.suffix.lower() == ".json":
            loaded = json.loads(text)
            raw_entries = loaded if isinstance(loaded, list) else loaded.get("repos", [])
        else:
            raw_entries = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]

    entries = [parse_repo_input_item(r) for r in raw_entries]
    print(f"[INPUT] Loaded {len(entries)} GitHub repositories")

    # Optional seed comment mining (pass BILIBILI_COOKIE for full pagination!)
    origin_comments: list[dict] = []
    bili_cookie = cfg.get("BILIBILI_COOKIE", "")
    if args.seed_bvid:
        try:
            vinfo = get_video_info(args.seed_bvid, cookie=bili_cookie)
            raw_cmts = fetch_comments(vinfo["aid"], max_pages=5, cookie=bili_cookie)
            mined = mine_mentions(raw_cmts, [e["name"] for e in entries])
            origin_comments = [
                {"user": f"{q['user']} ({q['like']}赞)" if q.get("like") else q["user"], "text": q["text"]}
                for q in mined["suggestedOriginQuotes"][:6]
            ]
            print(f"[COMMENTS] Mined {len(raw_cmts)} comments from {args.seed_bvid} -> {len(origin_comments)} OP quotes")
        except Exception as exc:
            print(f"[WARN] Seed comment mining failed for {args.seed_bvid}: {exc}")

    main_items: list[dict] = []
    oss_gems: list[dict] = []

    for idx, entry in enumerate(entries, 1):
        repo = entry["repo"]
        print(f"\n[{idx}/{len(entries)}] Scouting {entry['name']} ({repo}) ...")
        gh = fetch_github_metadata_resilient(repo)
        bili = find_best_dedicated_bili_video(entry, args.domain, cfg, ms_dir, min_views=args.min_views)

        if bili:
            scores, mults = compute_scores(gh["stars"], gh["forks"], bili)
            item_id = slugify(entry["name"])
            desc_clean = entry["detail"] or gh["description"] or f"{entry['name']}（{gh['lang']} / {gh['license']}）开源项目"
            main_items.append(
                {
                    "id": item_id,
                    "rank": 0,
                    "name": entry["name"],
                    "repo": repo,
                    "stars": gh["stars"],
                    "forks": gh["forks"],
                    "lang": gh["lang"],
                    "license": gh["license"],
                    "sourceTag": entry["sourceTag"],
                    "features": entry["features"] or gh["topics"][:3] or [gh["lang"], gh["license"]],
                    "pitch": entry["pitch"] or desc_clean[:42],
                    "specs": entry["specs"] or f"{gh['lang']} · {gh['license']}",
                    "detail": desc_clean,
                    "updatedAt": gh["updatedAt"],
                    "iconUrl": entry["iconUrl"],
                    "clipSec": 24.0,
                    "clipStartSec": 0.0,
                    "clipFile": "",
                    "multipliers": mults,
                    "bili": bili,
                    "scores": scores,
                    "subRanks": {"star": 0, "view": 0, "favorite": 0},
                }
            )
            print(
                f"  [MAIN] Total={scores['total']:,} (GH={scores['github']:,} + Bili={scores['bilibili']:,}) | "
                f"★{gh['stars']:,} | BV={bili['bvid']} ({bili['view']:,} 播, {bili['pubDate']})"
            )
        else:
            oss_gems.append(
                {
                    "name": entry["name"],
                    "repo": repo,
                    "badge": f"★ {gh['stars']:,} · {gh['lang']}",
                    "note": entry["detail"] or gh["description"] or f"{gh['lang']} 开源项目，B 站暂无单项目专题评测",
                    "updatedAt": gh["updatedAt"],
                    "iconUrl": entry["iconUrl"],
                    "_stars": gh["stars"],
                }
            )
            print(f"  [APPENDIX-OSS] No dedicated Bili video found | ★{gh['stars']:,} | upd={gh['updatedAt']}")
        time.sleep(0.25)

    # Sort mainRank descending & compute sub-ranks + clipFile/clipSec
    main_items.sort(key=lambda x: (-x["scores"]["total"], -x["stars"]))
    star_ord = {x["id"]: i + 1 for i, x in enumerate(sorted(main_items, key=lambda r: -r["stars"]))}
    view_ord = {x["id"]: i + 1 for i, x in enumerate(sorted(main_items, key=lambda r: -r["bili"]["view"]))}
    fav_ord = {x["id"]: i + 1 for i, x in enumerate(sorted(main_items, key=lambda r: -r["bili"]["favorite"]))}

    clips_prefix = args.clips_prefix.rstrip("/")
    for rank, item in enumerate(main_items, 1):
        item["rank"] = rank
        item["subRanks"] = {
            "star": star_ord[item["id"]],
            "view": view_ord[item["id"]],
            "favorite": fav_ord[item["id"]],
        }
        item["clipSec"] = 30.0 if rank <= 3 else (25.5 if rank <= 8 else 22.0)
        item["clipFile"] = f"{clips_prefix}/rank_{rank:02d}_{item['id']}.mp4"

    # Paginate OSS appendix gems (4 per page, sorted by stars desc)
    oss_gems.sort(key=lambda g: -g.pop("_stars", 0))
    appendix_pages: list[dict] = []
    for p_idx in range(0, len(oss_gems), 4):
        chunk = oss_gems[p_idx : p_idx + 4]
        page_no = p_idx // 4 + 1
        appendix_pages.append(
            {
                "pageTitle": "附页 A · 开源遗珠（B站暂无专题视频 · 不计分）"
                if page_no == 1
                else "附页 A · 开源遗珠（续 · 不计分）",
                "subtitle": "高星潜力开源项目，欢迎 UP 主去做专题评测！",
                "kind": "oss_no_video",
                "items": chunk,
            }
        )

    if args.closed_file:
        closed_items = json.loads(Path(args.closed_file).read_text(encoding="utf-8-sig"))
        if isinstance(closed_items, list) and closed_items:
            appendix_pages.append(
                {
                    "pageTitle": "附页 B · 闭源标杆对照（不计分）",
                    "subtitle": "体验很顶，但因未开源不参与本次开源榜计分",
                    "kind": "closed_source",
                    "items": closed_items[:4],
                }
            )

    # Optionally fetch real product icons concurrently (fast!)
    if args.icons_dir:
        import concurrent.futures

        icons_dir = Path(args.icons_dir)
        icons_dir.mkdir(parents=True, exist_ok=True)
        icons_prefix = (args.icons_prefix or f"icons/{icons_dir.name}").rstrip("/")

        icon_jobs: list[tuple[dict, str, Path, str]] = []
        for item in main_items:
            fname = f"rank_{item['rank']:02d}_{item['id']}.png"
            icon_jobs.append((item, item["repo"], icons_dir / fname, item.pop("iconUrl", "")))
        for p_i, page in enumerate(appendix_pages, 1):
            for a_i, ap in enumerate(page["items"], 1):
                fname = f"app_{p_i}_{a_i}_{slugify(ap['name'])}.png"
                icon_jobs.append((ap, ap.get("repo", ""), icons_dir / fname, ap.pop("iconUrl", "")))

        def _do_icon(job: tuple[dict, str, Path, str]) -> None:
            target, repo_s, dest, custom_u = job
            if dest.exists() or fetch_for_repo(repo_s, dest, custom_u):
                target["icon"] = f"{icons_prefix}/{dest.name}"

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(_do_icon, icon_jobs))
    else:
        for item in main_items:
            item.pop("iconUrl", None)
        for page in appendix_pages:
            for ap in page["items"]:
                ap.pop("iconUrl", None)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Export captae MCP download queue (directly feed captae_url -> captae.download)
    captae_queue = [
        {
            "rank": it["rank"],
            "id": it["id"],
            "name": it["name"],
            "repo": it["repo"],
            "updatedAt": it.get("updatedAt", ""),
            "bvid": it["bili"]["bvid"],
            "pubDate": it["bili"].get("pubDate", ""),
            "captae_url": it["bili"].pop("captae_url", None) or f"https://www.bilibili.com/video/{it['bili']['bvid']}",
            "title": it["bili"]["title"],
            "author": it["bili"]["author"],
            "view": it["bili"]["view"],
            "duration_sec": it["bili"]["duration"],
            "target_clip_sec": it["clipSec"],
            "target_clip_file": it["clipFile"],
        }
        for it in main_items
    ]
    queue_path = out_dir / "captae_download_queue.json"
    queue_path.write_text(json.dumps(captae_queue, ensure_ascii=False, indent=2), encoding="utf-8")

    dataset = {
        "brandTitle": args.brand_title,
        "issue": args.issue,
        "title": args.brand_title,
        "mission": args.mission,
        "subtitle": args.subtitle,
        "collectedAt": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "seedBvid": args.seed_bvid,
        "seedRepo": args.seed_repo,
        "originComments": origin_comments,
        "mainRank": main_items,
        "appendixPages": appendix_pages,
    }
    ranked_path = out_dir / "ranked_data.json"
    ranked_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write clean human-readable Markdown score report (includes BOTH GitHub updatedAt & Bilibili pubDate, zero external domains)
    lines = [
        f"# {args.brand_title} {args.issue} · 自动算分报告（{dataset['collectedAt']}）",
        "",
        f"- **主榜参评**：{len(main_items)} 款（有 B 站单项目专题视频）",
        f"- **附页开源遗珠**：{len(oss_gems)} 款（B 站暂无专题视频，不计分）",
        "",
        "## 主榜双维算分总表",
        "",
        "| 排名 | 项目 | 仓库 | Star | Fork | GH更新 | B站最高播 | 视频发布时间 | 播放 | 收藏 | GH分 | B站分 | **综合总分** |",
        "|:---:|---|---|---:|---:|:---:|---|:---:|---:|---:|---:|---:|---:|",
    ]
    for it in main_items:
        lines.append(
            f"| #{it['rank']:02d} | **{it['name']}** | `{it['repo']}` | {it['stars']:,} | {it['forks']:,} | "
            f"{it.get('updatedAt', '-')} | `{it['bili']['bvid']}` | {it['bili'].get('pubDate', '-')} | {it['bili']['view']:,} | "
            f"{it['bili']['favorite']:,} | {it['scores']['github']:,} | {it['scores']['bilibili']:,} | "
            f"**{it['scores']['total']:,}** |"
        )
    if oss_gems:
        lines += ["", "## 附页 · 开源遗珠（B 站暂无专题视频，不计分）", ""]
        for g in oss_gems:
            lines.append(f"- **{g['name']}**（`{g['repo']}` · {g['badge']} · GitHub 更新 `{g.get('updatedAt', '-')}`）")

    report_path = out_dir / "score_report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n" + "=" * 68)
    print(f"[DONE] ranked_data.json           -> {ranked_path}")
    print(f"[DONE] captae_download_queue.json -> {queue_path}")
    print(f"[DONE] score_report.md            -> {report_path}")
    print("=" * 68)


if __name__ == "__main__":
    main()
