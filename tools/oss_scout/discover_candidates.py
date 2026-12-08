#!/usr/bin/env python3
"""
VideoForge · cap-oss-scout · Stage 0: Zero-BV Auto Discovery from a Single GitHub Repo
=======================================================================================
Give this script ONLY a GitHub repo URL or `owner/repo` (e.g. `https://github.com/yuan278501381/Tools3000`)!
`--seed-bvid` and `--domain` are BOTH optional:

  1. Fetches seed GitHub metadata (description, topics, language, stars) and auto-infers domain keywords
     when `--domain` is omitted.
  2. When `--seed-bvid` is omitted, automatically calls `guohuiyuan/media-scout` + Bilibili `order=click`
     to find the HIGHEST-VIEW dedicated Bilibili video recommending the seed project!
  3. Mines that top Bilibili video's comment section (hot comments + sub-replies):
     - Direct `owner/repo` mentions
     - Recommended English/CamelCase & Chinese software mentions
     - Auto-verifies each mention against GitHub Search to separate:
         * `评论区推荐` (verified open-source GitHub repos)
         * `closed_candidates.json` (likely closed-source benchmarks, e.g. PixPin / Snipaste)
  4. Scouts similar high-star GitHub open-source repositories in the same domain (`GitHub高星`)
  5. Writes editable `repos.txt` + `closed_candidates.json` + `comments.json` + `discovery_report.md`

Usage:
  python tools/oss_scout/discover_candidates.py `
    --seed-repo https://github.com/yuan278501381/Tools3000 `
    --out-dir work/tools3000_test
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from bilibili_comments import GITHUB_REPO_RE, TOOL_TOKEN_RE, fetch_comments, get_video_info, mine_mentions
from build_oss_rank_data import (
    _bili_search_raw,
    _clean_repo,
    fetch_github_metadata_resilient,
    find_best_dedicated_bili_video,
    load_media_scout_env,
    locate_media_scout,
)
from scout_rank import gh_headers, http_json

# Noise tokens that appear in Bilibili tech comments but are NOT product names
NOISE_TOKENS = {
    "windows", "macos", "linux", "android", "ios", "mac", "win", "win10", "win11",
    "github", "gitee", "bilibili", "google", "microsoft", "apple", "openai", "deepseek",
    "python", "rust", "golang", "java", "cpp", "csharp", "typescript", "javascript",
    "electron", "webview", "webview2", "tauri", "flutter", "react", "vue", "qt", "wpf",
    "http", "https", "url", "api", "ocr", "gif", "png", "jpg", "mp4", "exe", "dmg", "apk",
    "pro", "vip", "free", "open", "source", "oss", "app", "tool", "tools", "bug", "bugs",
    "cpu", "gpu", "ram", "ssd", "hdd", "ui", "ux", "gui", "cli", "sdk", "dll", "zip",
    "ctrl", "alt", "shift", "esc", "tab", "enter", "pin", "top", "hot", "new", "old",
    "pdf", "svg", "css", "html", "json", "xml", "sql", "utf", "arm", "x64", "x86",
    "steam", "office", "excel", "word", "chrome", "edge", "firefox", "vscode",
}

# Domain specs: regex, all-time + rising-star GitHub queries, Bilibili reverse-radar queries, positive terms, allow_mobile
ONE_YEAR_AGO = (dt.date.today() - dt.timedelta(days=365)).isoformat()

DOMAIN_SPECS: list[dict] = [
    {
        "pattern": r"snipaste|截图|贴图|screenshot|screen\s*capture|snip",
        "zh": "截图",
        "gh_queries": [
            "topic:screenshot stars:>=300",
            "topic:screen-capture stars:>=200",
            "screenshot ocr pin stars:>=100",
            f"screenshot OR 截图 OR 贴图 stars:50..15000 pushed:>={ONE_YEAR_AGO}",
            "snipaste alternative OR 平替 OR 替代 OR 截图工具 stars:>=30",
            "截图 贴图 开源 stars:>=30",
        ],
        "bili_radar": [
            "GitHub 开源 截图",
            "开源 截图工具 Snipaste",
            "Snipaste 平替 开源",
            "开源 截图 贴图 软件",
            "截图 工具 开源 免费",
        ],
        "positive": ["screenshot", "capture", "snip", "ocr", "pin", "截图", "贴图", "录屏", "取色", "截屏"],
        "allow_mobile": False,
    },
    {
        "pattern": r"music|音乐|播放器|player|audio|spotify|flac",
        "zh": "音乐",
        "gh_queries": [
            "topic:music-player stars:>=500",
            f"music player desktop OR android stars:200..15000 pushed:>={ONE_YEAR_AGO}",
            f"音乐播放器 OR 听歌 OR 音乐下载 stars:150..20000 pushed:>={ONE_YEAR_AGO}",
            "音乐播放器 OR 音乐下载 stars:>=500",
            f"bilibili 音乐 OR B站 音乐播放器 OR bilibili music stars:>=100",
            "music downloader lossless OR flac OR spotify stars:>=300",
            "navidrome OR subsonic OR self-hosted music stars:>=500",
            "youtube music client OR netease music stars:>=500",
        ],
        "bili_radar": [
            "GitHub 开源 音乐",
            "开源 音乐播放器",
            "开源 听歌 APP",
            "开源 音乐下载 无损",
            "B站 音乐播放器 开源",
        ],
        "positive": ["music", "audio", "player", "song", "flac", "spotify", "mp3", "subsonic", "navidrome", "音乐", "听歌", "歌单", "音源", "无损", "播放器", "b站", "bilibili"],
        "allow_mobile": True,
    },
    {
        "pattern": r"launcher|启动器|raycast|alfred|utools|everything|listary|file-search",
        "zh": "启动器",
        "gh_queries": [
            "topic:launcher windows OR macos stars:>=500",
            f"launcher OR everything OR listary stars:300..15000 pushed:>={ONE_YEAR_AGO}",
            f"快速搜索 OR 启动器 stars:200..15000 pushed:>={ONE_YEAR_AGO}",
            "application launcher clipboard search stars:>=300",
        ],
        "bili_radar": ["GitHub 开源 启动器", "开源 快速搜索 Everything Listary"],
        "positive": ["launcher", "search", "everything", "listary", "raycast", "alfred", "utools", "clipboard", "启动器", "搜索", "秒搜", "剪贴板"],
        "allow_mobile": False,
    },
    {
        "pattern": r"note|笔记|markdown|obsidian|notion|知识库",
        "zh": "笔记",
        "gh_queries": [
            "topic:note-taking stars:>=1000",
            f"markdown note taking stars:300..15000 pushed:>={ONE_YEAR_AGO}",
        ],
        "bili_radar": ["GitHub 开源 笔记", "开源 知识库 笔记软件"],
        "positive": ["note", "markdown", "knowledge", "wiki", "笔记", "知识库"],
        "allow_mobile": True,
    },
    {
        "pattern": r"download|下载器|aria2|yt-dlp|torrent|磁力",
        "zh": "下载器",
        "gh_queries": [
            "topic:video-downloader stars:>=500",
            f"downloader gui stars:300..15000 pushed:>={ONE_YEAR_AGO}",
        ],
        "bili_radar": ["GitHub 开源 下载器", "开源 视频下载 工具"],
        "positive": ["download", "downloader", "yt-dlp", "aria2", "torrent", "下载"],
        "allow_mobile": True,
    },
    {
        "pattern": r"clipboard|剪贴板",
        "zh": "剪贴板",
        "gh_queries": [
            "topic:clipboard-manager stars:>=300",
            f"clipboard manager stars:200..15000 pushed:>={ONE_YEAR_AGO}",
        ],
        "bili_radar": ["GitHub 开源 剪贴板"],
        "positive": ["clipboard", "paste", "剪贴板"],
        "allow_mobile": False,
    },
    {
        "pattern": r"terminal|终端",
        "zh": "终端",
        "gh_queries": [
            "topic:terminal-emulator stars:>=1000",
            f"terminal emulator stars:300..15000 pushed:>={ONE_YEAR_AGO}",
        ],
        "bili_radar": ["GitHub 开源 终端"],
        "positive": ["terminal", "shell", "ssh", "终端"],
        "allow_mobile": False,
    },
]

BAD_REPO_NAME_BASE_RE = re.compile(
    r"(awesome|keygen|crack|patch|feedback|docs|website|tutorial|example|demo|"
    r"puppeteer|playwright|selenium|html2canvas|workers|clash|v2ray|bpsub|proxy|dictatorship)",
    re.IGNORECASE,
)

BAD_MOBILE_RE = re.compile(r"(android|ios)", re.IGNORECASE)

BAD_DESC_PHRASES = (
    "javascript library", "js library", "npm package", "headless browser", "browser extension",
    "chrome extension", "firefox extension", "python library", "rust crate", "go package",
    "issue tracker", "bug report", "feedback", "keygen", "license generator", "crack",
    "cloudflare workers", "proxy", "v2ray", "web scraping", "screenshot api", "api for",
    "propaganda",
)


def is_bad_repo(full_name: str, allow_mobile: bool) -> bool:
    if BAD_REPO_NAME_BASE_RE.search(full_name or ""):
        return True
    if not allow_mobile and BAD_MOBILE_RE.search(full_name or ""):
        return True
    return False


def infer_domain_spec(seed_desc: str, seed_topics: list[str], bili_title: str, domain_override: str = "") -> dict:
    """Return full domain spec dict (gh_queries, bili_radar, positive, zh, allow_mobile)."""
    if domain_override.strip():
        for spec in DOMAIN_SPECS:
            if re.search(spec["pattern"], domain_override, re.IGNORECASE):
                return spec
    blob = f"{seed_desc} {' '.join(seed_topics)} {bili_title}"
    for spec in DOMAIN_SPECS:
        if re.search(spec["pattern"], blob, re.IGNORECASE):
            return spec
    kw = domain_override.strip() or (seed_topics[0] if seed_topics else "")
    return {
        "zh": kw,
        "gh_queries": [f"{kw} stars:>=200", f"{kw} stars:300..15000 pushed:>={ONE_YEAR_AGO}"] if kw else [],
        "bili_radar": [f"GitHub 开源 {kw}"] if kw else [],
        "positive": [t.lower() for t in re.split(r"[\s,/]+", kw) if len(t) >= 2],
        "allow_mobile": True,
    }


def gh_search_repos(query: str, per_page: int = 20) -> tuple[list[dict], bool]:
    """Return (items, rate_limited)."""
    url = (
        "https://api.github.com/search/repositories"
        f"?q={urllib.parse.quote(query)}&sort=stars&order=desc&per_page={min(30, per_page)}"
    )
    try:
        data = http_json(url, gh_headers(), timeout=16)
        return list(data.get("items") or []), False
    except Exception as exc:
        rl = "403" in str(exc) or "rate limit" in str(exc).lower()
        print(f"  [WARN] GitHub search failed for '{query}': {exc}")
        return [], rl


def resolve_token_to_github_repo(token: str, allow_mobile: bool = True) -> tuple[dict | None, bool]:
    """Resolve a tool name mentioned in Bilibili comments/videos using 1 API call."""
    tl = token.lower().replace("-", "").replace("_", "")
    items, rl = gh_search_repos(token, per_page=10)
    if rl:
        return None, True
    best: dict | None = None
    for it in items:
        if not it.get("language") or it.get("language") == "Markdown":
            continue
        if is_bad_repo(it.get("full_name") or "", allow_mobile):
            continue
        rname = (it.get("name") or "").lower().replace("-", "").replace("_", "")
        desc = ((it.get("description") or "") + " " + " ".join(it.get("topics") or [])).lower()
        if any(b in desc for b in BAD_DESC_PHRASES):
            continue
        if rname == tl:
            stars = int(it.get("stargazers_count", 0))
            if stars < 5:
                continue
            if best is None or stars > int(best.get("stargazers_count", 0)):
                best = dict(it)
    return best, False


def bilibili_reverse_radar(
    radar_queries: list[str],
    positive_terms: list[str],
    allow_mobile: bool,
    cfg: dict[str, str],
    ms_dir: Path | None,
    selected: dict[str, dict],
    max_videos: int = 30,
) -> int:
    """
    4-bucket Reverse-radar: search Bilibili for trending, high-favorite, and recent breakout
    open-source videos in the domain (totalrank + click + stow + pubdate), inspect each video's
    title, description, AND pinned/top comments for GitHub repo URLs and project names, so
    2025-2026 rising hits (NeriPlayer, BBPlayer, BiliMusic-Desktop, WinShun, HotDownloader)
    are never drowned out by older 200k-view classics!
    """
    if not radar_queries:
        return 0
    bili_cookie = cfg.get("BILIBILI_COOKIE", "")
    bad_prefixes = {"blob", "tree", "docs", "en-us", "zh-cn", "assets", "images", "src", "dist", "http", "https", "www"}

    vids: dict[str, dict] = {}
    for q in radar_queries[:5]:
        for order in ("totalrank", "click", "stow", "pubdate"):
            for r in _bili_search_raw(q, order, 12, cfg, ms_dir):
                bvid = r["bvid"]
                if not bvid:
                    continue
                if bvid not in vids:
                    vids[bvid] = dict(r)
                    vids[bvid]["_orders"] = {order}
                else:
                    vids[bvid]["play"] = max(vids[bvid]["play"], r["play"])
                    vids[bvid]["fav"] = max(vids[bvid].get("fav", 0), r.get("fav", 0))
                    vids[bvid]["_orders"].add(order)
            time.sleep(0.15)

    # 3-bucket fair selection: top high-play + top high-fav + top recent breakouts (not play-only!)
    all_v = list(vids.values())
    by_play = sorted(all_v, key=lambda x: -x["play"])[:12]
    by_fav = sorted(all_v, key=lambda x: -(x.get("fav", 0)))[:12]
    by_recent = sorted(
        [v for v in all_v if "pubdate" in v.get("_orders", set()) and v["play"] >= 200],
        key=lambda x: -(x.get("fav", 0) * 15 + x["play"]),
    )[:12]
    merged: dict[str, dict] = {}
    for bucket in (by_play, by_fav, by_recent):
        for v in bucket:
            if v["bvid"] not in merged and len(merged) < max_videos:
                merged[v["bvid"]] = v
    ranked_vids = list(merged.values())
    print(f"  [BILI-RADAR] Sampled {len(ranked_vids)} unique videos across play/fav/recent buckets (pool={len(all_v)})")
    added = 0
    candidate_tokens: dict[str, str] = {}

    for v in ranked_vids:
        bvid = v["bvid"]
        title = v["title"]
        desc = ""
        aid = 0
        try:
            res = http_json(
                f"https://api.bilibili.com/x/web-interface/view?bvid={urllib.parse.quote(bvid)}",
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Referer": f"https://www.bilibili.com/video/{bvid}/",
                    "Cookie": bili_cookie or "buvid3=00000000-0000-4000-8000-000000000000infoc",
                },
                timeout=10,
            )
            if res.get("code") == 0:
                vdata = res.get("data") or {}
                desc = (vdata.get("desc") or "").strip()
                aid = int(vdata.get("aid") or 0)
        except Exception:
            pass

        # Also inspect top/pinned comment (1 page) where Bilibili UP主 frequently post GitHub links!
        cmt_blob = ""
        if aid and bili_cookie:
            try:
                cres = http_json(
                    f"https://api.bilibili.com/x/v2/reply/main?type=1&oid={aid}&mode=3&ps=10",
                    {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Referer": f"https://www.bilibili.com/video/{bvid}/",
                        "Cookie": bili_cookie,
                    },
                    timeout=8,
                )
                if cres.get("code") == 0:
                    cdata = cres.get("data") or {}
                    top_r = ((cdata.get("top") or {}).get("upper")) or None
                    replies = ([top_r] if top_r else []) + list(cdata.get("replies") or [])[:6]
                    cmt_blob = "\n".join((r.get("content") or {}).get("message", "") for r in replies if r)
            except Exception:
                pass

        blob = f"{title}\n{desc}\n{cmt_blob}"
        # 1) Direct github.com/owner/repo links in video description or pinned/top comments
        for m in re.findall(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]{2,})", blob, re.IGNORECASE):
            repo_clean = m.rstrip("/.,;:!?）)】'\"")
            owner, rname = repo_clean.split("/", 1)
            if owner.lower() in bad_prefixes or "." in rname or repo_clean.lower() in selected:
                continue
            try:
                rd = http_json(f"https://api.github.com/repos/{repo_clean}", gh_headers(), timeout=10)
                if not rd.get("language") or is_bad_repo(rd["full_name"], allow_mobile):
                    continue
                dlow = f"{rd['full_name']} {rd.get('description') or ''} {' '.join(rd.get('topics') or [])}".lower()
                if positive_terms and not any(pt in dlow for pt in positive_terms):
                    continue
                selected[rd["full_name"].lower()] = {
                    "repo": rd["full_name"],
                    "name": rd["name"],
                    "bvid": bvid,
                    "sourceTag": "B站爆款反搜",
                    "stars": int(rd.get("stargazers_count", 0)),
                    "lang": rd.get("language") or "Multi",
                    "reason": f"B站热门开源视频 {bvid} ({v['play']:,} 播) 简介/评论反搜命中",
                }
                print(f"  [BILI-RADAR-URL] {rd['full_name']} (★{rd['stargazers_count']:,}) <- {bvid}")
                added += 1
            except Exception:
                pass

        # 2) Software tokens mentioned in video title (e.g. NeriPlayer, WinShun, BBPlayer, BiliMusic)
        cleaned_t = re.sub(r"https?://\S+", " ", title)
        for tok in TOOL_TOKEN_RE.findall(cleaned_t):
            tl = tok.lower()
            if tl in NOISE_TOKENS or len(tl) < 4 or tl.isdigit():
                continue
            if tl not in candidate_tokens:
                candidate_tokens[tl] = f"{tok}|{bvid}|{v['play']}"
        time.sleep(0.12)

    for tl, packed in list(candidate_tokens.items())[:25]:
        tok, bvid, play_s = packed.split("|", 2)
        if any(v["name"].lower().replace("-", "") == tl.replace("-", "") for v in selected.values()):
            continue
        hit, rl = resolve_token_to_github_repo(tok, allow_mobile=allow_mobile)
        if rl:
            break
        if hit and hit["full_name"].lower() not in selected:
            dlow = f"{hit['full_name']} {hit.get('description') or ''} {' '.join(hit.get('topics') or [])}".lower()
            if positive_terms and not any(pt in dlow for pt in positive_terms):
                continue
            selected[hit["full_name"].lower()] = {
                "repo": hit["full_name"],
                "name": hit["name"],
                "bvid": bvid,
                "sourceTag": "B站爆款反搜",
                "stars": int(hit.get("stargazers_count", 0)),
                "lang": hit.get("language") or "Multi",
                "reason": f"B站爆款视频 {bvid} ({int(play_s):,} 播) 标题反搜 '{tok}' 命中",
            }
            print(f"  [BILI-RADAR-TOK] '{tok}' -> {hit['full_name']} (★{hit['stargazers_count']:,}) <- {bvid}")
            added += 1
        time.sleep(0.22)

    return added


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stage 0: Given a GitHub repo, auto-find its highest-view Bilibili video, mine comments, and scout similar GitHub OSS repos."
    )
    parser.add_argument("--seed-repo", required=True, help="Seed GitHub repo URL or owner/repo (e.g. https://github.com/yuan278501381/Tools3000)")
    parser.add_argument("--seed-bvid", default="", help="Optional seed Bilibili BV ID (auto-discovered via media-scout if omitted!)")
    parser.add_argument("--domain", default="", help="Optional domain search keywords (auto-inferred from repo & video if omitted)")
    parser.add_argument("--query", default="", help="Optional explicit GitHub search query")
    parser.add_argument("--media-scout", default="", help="Optional path to guohuiyuan/media-scout")
    parser.add_argument("--comment-pages", type=int, default=5, help="Bilibili comment pages to scrape (default: 5)")
    parser.add_argument("--github-limit", type=int, default=80, help="Max similar GitHub repos to scout across all queries (default: 80)")
    parser.add_argument("--min-stars", type=int, default=100, help="Min stars for GitHub similar search (default: 100)")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ms_dir = locate_media_scout(args.media_scout)
    cfg = load_media_scout_env(ms_dir)
    bili_cookie = cfg.get("BILIBILI_COOKIE", "")

    seed_repo = _clean_repo(args.seed_repo)
    seed_name = seed_repo.split("/", 1)[-1]
    print(f"[0/4] Inspecting seed GitHub repo: {seed_repo} ...")
    seed_gh = fetch_github_metadata_resilient(seed_repo)
    print(f"  ★{seed_gh['stars']:,} | {seed_gh['lang']} | upd={seed_gh['updatedAt']} | desc={seed_gh['description'][:70]}")

    # Step 1: Auto-discover highest-view Bilibili video for seed_repo via media-scout if --seed-bvid omitted
    seed_bvid = args.seed_bvid.strip()
    seed_bili_info: dict | None = None
    if not seed_bvid:
        print(f"[1/4] Auto-finding highest-view Bilibili video recommending '{seed_name}' via media-scout ...")
        seed_bili_info = find_best_dedicated_bili_video(
            {"repo": seed_repo, "name": seed_name, "aliases": [], "bvid": ""},
            args.domain,
            cfg,
            ms_dir,
            min_views=50,
        )
        if not seed_bili_info:
            raise SystemExit(f"[ERR] No Bilibili video found for {seed_name}; please specify --seed-bvid manually.")
        seed_bvid = seed_bili_info["bvid"]
        print(
            f"  [FOUND TOP VIDEO] {seed_bvid} | {seed_bili_info['view']:,} 播 | "
            f"@{seed_bili_info['author']} | {seed_bili_info['pubDate']} | {seed_bili_info['title']}"
        )
    else:
        print(f"[1/4] Using provided seed Bilibili video: {seed_bvid}")

    vinfo = get_video_info(seed_bvid, cookie=bili_cookie)
    spec = infer_domain_spec(seed_gh["description"], seed_gh.get("topics", []), vinfo["title"], args.domain.strip())
    gh_queries_auto = spec["gh_queries"]
    bili_radar_queries = spec["bili_radar"]
    positive_terms = list(spec["positive"])
    allow_mobile = bool(spec.get("allow_mobile", True))
    gh_domain = args.domain.strip()
    zh_domain = spec["zh"] or gh_domain
    print(f"  [DOMAIN] Bilibili='{zh_domain}' | GH queries={len(gh_queries_auto)} | Bili radar={bili_radar_queries} | allow_mobile={allow_mobile}")

    selected: dict[str, dict] = {
        seed_repo.lower(): {
            "repo": seed_repo,
            "name": seed_name,
            "bvid": seed_bvid,
            "sourceTag": "本期种子",
            "stars": seed_gh["stars"],
            "lang": seed_gh["lang"],
            "reason": f"种子项目（最高播 B 站视频 {seed_bvid}，{vinfo['stat'].get('view', 0):,} 播）",
        }
    }

    # Step 2: Mine comments from the seed video (full pagination when BILIBILI_COOKIE is configured!)
    print(f"[2/4] Mining comments from {seed_bvid} (aid={vinfo['aid']}, cookie={'ON' if bili_cookie else 'GUEST'}) ...")
    comments = fetch_comments(vinfo["aid"], max_pages=args.comment_pages, cookie=bili_cookie)
    mined = mine_mentions(comments, ["微信", "QQ", "腾讯", "截图吧", "轻雪", "火焰截图", "Snipaste", "PixPin", "Shottr", "FastStone"])
    (out_dir / "comments.json").write_text(
        json.dumps({"seedVideo": vinfo, "commentCount": len(comments), "mining": mined, "comments": comments}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"  Fetched {len(comments)} comments | direct repos={len(mined['topRepoMentions'])} | raw tool tokens={len(mined['topToolTokens'])}")

    # 2a. Direct owner/repo mentions in comments
    # Skip non-repo path fragments accidentally matched in markdown/URLs
    bad_repo_prefixes = {"blob", "tree", "docs", "en-us", "zh-cn", "assets", "images", "src", "dist"}
    for repo_mention, cnt in mined["topRepoMentions"][:10]:
        if repo_mention.split("/", 1)[0].lower() in bad_repo_prefixes or "." in repo_mention.split("/", 1)[1]:
            continue
        key = repo_mention.lower()
        if key in selected:
            continue
        try:
            rd = http_json(f"https://api.github.com/repos/{repo_mention}", gh_headers(), timeout=10)
            selected[key] = {
                "repo": rd["full_name"],
                "name": rd["name"],
                "bvid": "",
                "sourceTag": "评论区推荐",
                "stars": int(rd.get("stargazers_count", 0)),
                "lang": rd.get("language") or "Multi",
                "reason": f"评论区直接贴出仓库 (提及 {cnt} 次)",
            }
            print(f"  [CMT-REPO] {rd['full_name']} (★{rd['stargazers_count']:,})")
        except Exception:
            pass
        time.sleep(0.25)

    # 2b. Tool tokens mentioned in comments -> verify against GitHub OSS vs closed-source
    closed_candidates: list[dict] = []
    first_kw = gh_domain.split()[0] if gh_domain else (zh_domain or "")
    if len(comments) <= 10 and not bili_cookie:
        print("  [TIP] 未配置 BILIBILI_COOKIE，B站游客接口仅返回前 3 条热评楼；在 tools/media_scout/.env 配置 BILIBILI_COOKIE 可翻页抓取全部评论！")
    # 2c. Only append 微信/QQ截图 built-in benchmark when the domain is actually screenshots!
    kw_counts = mined.get("keywordCounts") or {}
    if zh_domain == "截图" and (kw_counts.get("微信", 0) > 0 or kw_counts.get("QQ", 0) > 0):
        cnt_wx = kw_counts.get("微信", 0) + kw_counts.get("QQ", 0)
        if not any("微信" in c["name"] for c in closed_candidates):
            closed_candidates.append(
                {
                    "name": "微信 / QQ 截图",
                    "repo": "闭源客户端内置",
                    "badge": f"评论区提及 {cnt_wx} 次 · 闭源内置",
                    "note": f"在 {seed_bvid} 评论区被观众提及 {cnt_wx} 次的国民内置截图工具",
                }
            )
    for tok, cnt in mined["topToolTokens"][:8]:
        tl = tok.lower()
        if tl in NOISE_TOKENS or tl == seed_name.lower() or len(tl) < 3:
            continue
        if any(v["name"].lower() == tl for v in selected.values()):
            continue
        hit, rl = resolve_token_to_github_repo(tok, allow_mobile=allow_mobile)
        if rl:
            print(f"  [RATE-LIMIT] GitHub Search 限流，跳过 '{tok}' 校验（可配 GITHUB_TOKEN 解锁 30次/分）")
            continue
        if hit:
            key = hit["full_name"].lower()
            if key not in selected:
                selected[key] = {
                    "repo": hit["full_name"],
                    "name": hit["name"],
                    "bvid": "",
                    "sourceTag": "评论区推荐",
                    "stars": int(hit.get("stargazers_count", 0)),
                    "lang": hit.get("language") or "Multi",
                    "reason": f"评论区提及 '{tok}' ({cnt} 次) → 命中开源库",
                }
                print(f"  [CMT-OSS]  '{tok}' (x{cnt}) -> {hit['full_name']} (★{hit['stargazers_count']:,})")
        else:
            closed_candidates.append(
                {
                    "name": tok,
                    "repo": "闭源待确认",
                    "badge": f"评论区提及 {cnt} 次 · 疑似闭源",
                    "note": f"在 {seed_bvid} 评论区被观众提及 {cnt} 次，未找到对应官方开源库",
                }
            )
            print(f"  [CMT-CLOSED?] '{tok}' (x{cnt}) -> 疑似闭源标杆")
        time.sleep(0.3)

    # Step 3A: GitHub all-time high-star + recent 1-year rising-star search (strictly domain-filtered!)
    search_queries: list[str] = []
    if args.query.strip():
        search_queries.append(args.query.strip())
    elif gh_domain and not gh_queries_auto:
        search_queries = [
            f"{gh_domain} stars:>={args.min_stars}",
            f"{gh_domain} stars:300..15000 pushed:>={ONE_YEAR_AGO}",
        ]
    else:
        search_queries = list(gh_queries_auto)
    print(f"[3A/4] Searching GitHub all-time & rising-star OSS projects ({len(search_queries)} queries) ...")

    added_gh = 0
    per_query_cap = max(10, args.github_limit // max(1, len(search_queries)) + 4)
    for q in search_queries:
        print(f"  Query: {q}")
        gh_items, rl = gh_search_repos(q, per_page=25)
        if rl:
            print("  [RATE-LIMIT] GitHub Search 达到限流上限，停止追加搜索")
            break
        q_added = 0
        for it in gh_items:
            if added_gh >= args.github_limit or q_added >= per_query_cap:
                break
            key = it["full_name"].lower()
            if key in selected:
                continue
            lang = it.get("language") or ""
            if not lang or lang in {"Markdown", "Shell"}:
                continue
            rlow = it["full_name"].lower()
            dlow = f"{it.get('description') or ''} {' '.join(it.get('topics') or [])}".lower()
            if is_bad_repo(rlow, allow_mobile):
                continue
            if any(bad in dlow for bad in BAD_DESC_PHRASES):
                continue
            if positive_terms and not any(pt in rlow or pt in dlow for pt in positive_terms):
                continue
            is_rising = "pushed:>=" in q
            selected[key] = {
                "repo": it["full_name"],
                "name": it["name"],
                "bvid": "",
                "sourceTag": "GitHub新星" if is_rising else "GitHub高星",
                "stars": int(it.get("stargazers_count", 0)),
                "lang": lang,
                "reason": f"GitHub {'近一年黑马' if is_rising else '同类高星'}搜库命中 ({lang})",
            }
            added_gh += 1
            q_added += 1
        time.sleep(0.35)

    # Step 3B: Bilibili reverse-radar (find trending 2025-2026 breakout OSS tools via Bilibili videos!)
    print(f"[3B/4] Running 4-bucket Bilibili reverse-radar ({bili_radar_queries}) ...")
    added_radar = bilibili_reverse_radar(
        bili_radar_queries, positive_terms, allow_mobile, cfg, ms_dir, selected, max_videos=30
    )
    print(f"  Bilibili reverse-radar added {added_radar} breakout OSS repos!")

    # Step 4: Write outputs
    ordered = sorted(
        selected.values(),
        key=lambda r: (0 if r["sourceTag"] == "本期种子" else (1 if r["sourceTag"] == "评论区推荐" else 2), -r["stars"]),
    )

    repo_lines = [
        f"# Candidate GitHub repos auto-discovered from seed {seed_repo} (top Bili video {seed_bvid})",
        "# Format: owner/repo | DisplayName | aliases | optionalBV | sourceTag",
        "",
    ]
    for r in ordered:
        repo_lines.append(f"{r['repo']} | {r['name']} |  | {r['bvid']} | {r['sourceTag']}")

    repos_txt = out_dir / "repos.txt"
    repos_txt.write_text("\n".join(repo_lines) + "\n", encoding="utf-8")

    closed_path = out_dir / "closed_candidates.json"
    closed_path.write_text(json.dumps(closed_candidates, ensure_ascii=False, indent=2), encoding="utf-8")

    report_lines = [
        f"# 候选开源项目池发现报告",
        "",
        f"- **种子仓库**：`{seed_repo}`（★ {seed_gh['stars']:,} · {seed_gh['lang']} · 更新 `{seed_gh['updatedAt']}`）",
        f"- **自动定位最高播 B 站视频**：`{seed_bvid}`（@{vinfo['author']} · {vinfo['stat'].get('view', 0):,} 播 · 《{vinfo['title']}》）",
        f"- **评论区抓取条数**：{len(comments)} 条（含子回复）",
        f"- **发现开源候选**：{len(ordered)} 款 → 已写入 `repos.txt`",
        f"- **发现疑似闭源标杆**：{len(closed_candidates)} 款 → 已写入 `closed_candidates.json`",
        "",
        "## 候选开源项目列表（按来源 & Stars 排序）",
        "",
        "| 来源 | 项目 | 仓库 | Stars | 语言 | 入选原因 |",
        "|:---:|---|---|---:|:---:|---|",
    ]
    for r in ordered:
        report_lines.append(f"| {r['sourceTag']} | **{r['name']}** | `{r['repo']}` | {r['stars']:,} | {r['lang']} | {r['reason']} |")

    if closed_candidates:
        report_lines += ["", "## 评论区疑似闭源标杆（可放片尾附页对照）", ""]
        for c in closed_candidates:
            report_lines.append(f"- **{c['name']}**（{c['badge']}）")

    report_path = out_dir / "discovery_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print("\n" + "=" * 72)
    print(f"[4/4] DONE! Seed={seed_repo} | Auto Top BV={seed_bvid}")
    print(f"      OSS candidates ({len(ordered)})    -> {repos_txt}")
    print(f"      Closed candidates ({len(closed_candidates)}) -> {closed_path}")
    print(f"      Report                        -> {report_path}")
    print("=" * 72)


if __name__ == "__main__":
    main()
