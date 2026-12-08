#!/usr/bin/env python3
"""
VideoForge · cap-oss-scout · Dual-Dimension OSS Scout & Transparent Rank Scorer
1. Scouts GitHub open-source repos (by search query and/or curated candidate JSON)
2. Fetches live GitHub Stars, Forks, Language, License, and rate-limit-free `commits.atom`
   latest update date (`updatedAt`)
3. Fetches live Bilibili single-project top-view video metrics + exact `pubDate`
4. Computes transparent dual-dimension scores matching《大肥鱼开源榜》formula:
     corrG      = min(1, (30000 + stars) / (2 * stars))
     githubPts  = round((stars * 10 + forks * 25) * corrG)
     corrA      = min(1, (100000 + view) / (2 * view))
     biliPts    = round(view * corrA + like*10 + coin*20 + fav*20 + reply*30 + share*20 + danmaku*10)
     totalPts   = githubPts + biliPts
5. Splits projects cleanly into:
   - mainRank: OSS projects with a dedicated Bilibili video (scored & ranked)
   - appendixPages: OSS gems without dedicated video (with GitHub updatedAt) + closed-source benchmarks

Usage:
  # Mode A: Discover GitHub candidates by domain keyword
  python tools/oss_scout/scout_rank.py discover --query "screenshot ocr snipaste" --limit 25 --out work/topic/discovered.json

  # Mode B: Score & enrich a curated candidates.json into ranked_data.json
  python tools/oss_scout/scout_rank.py score --input work/topic/candidates.json --out work/topic/ranked_data.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "VideoForge-OssScout/1.0 (https://github.com/videoforge)"
BILI_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


_CACHED_GH_TOKEN: str | None = None


def _load_github_token() -> str:
    global _CACHED_GH_TOKEN
    if _CACHED_GH_TOKEN is not None:
        return _CACHED_GH_TOKEN
    tok = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if not tok:
        repo_root = Path(__file__).resolve().parent.parent.parent
        for env_file in [
            repo_root / "tools" / "media_scout" / ".env",
            repo_root / "keys.env",
            repo_root / ".env",
            repo_root.parent / "media-scout" / ".env",
        ]:
            if not env_file.is_file():
                continue
            for raw in env_file.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() in {"GITHUB_TOKEN", "GH_TOKEN"}:
                    v = v.strip().strip('"').strip("'")
                    if v:
                        tok = v
                        break
            if tok:
                break
    _CACHED_GH_TOKEN = tok
    return tok


def gh_headers() -> dict[str, str]:
    h = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    tok = _load_github_token()
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def http_json(url: str, headers: dict[str, str], timeout: int = 18) -> dict:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def fetch_github_updated_atom(repo: str) -> str:
    """Fetch latest commit date (YYYY-MM-DD) via public commits.atom (zero API rate limit)."""
    url = f"https://github.com/{repo}/commits.atom"
    req = urllib.request.Request(url, headers={"User-Agent": BILI_UA})
    try:
        xml = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="replace")
        m = re.search(r"<entry>[\s\S]*?<updated>(\d{4}-\d{2}-\d{2})", xml) or re.search(
            r"<updated>(\d{4}-\d{2}-\d{2})", xml
        )
        return m.group(1) if m else ""
    except Exception:
        return ""


def fetch_github_repo(repo: str) -> dict:
    info: dict = {}
    try:
        data = http_json(f"https://api.github.com/repos/{repo}", gh_headers())
        lic = (data.get("license") or {}).get("spdx_id") or "Open Source"
        if lic == "NOASSERTION":
            lic = "Open Source"
        info = {
            "stars": int(data.get("stargazers_count", 0)),
            "forks": int(data.get("forks_count", 0)),
            "lang": data.get("language") or "Multi",
            "license": lic,
            "description": (data.get("description") or "").strip(),
        }
    except Exception as exc:
        print(f"[WARN] GitHub API failed for {repo} (falling back to provided fields): {exc}")
    updated_at = fetch_github_updated_atom(repo)
    if updated_at:
        info["updatedAt"] = updated_at
    return info


def fetch_bili_video(bvid: str, cookie: str = "") -> dict:
    ck = cookie.strip() or os.environ.get("BILIBILI_COOKIE", "").strip() or "buvid3=00000000-0000-4000-8000-000000000000infoc"
    res = http_json(
        f"https://api.bilibili.com/x/web-interface/view?bvid={urllib.parse.quote(bvid)}",
        {
            "User-Agent": BILI_UA,
            "Referer": f"https://www.bilibili.com/video/{bvid}/",
            "Origin": "https://www.bilibili.com",
            "Cookie": ck,
        },
    )
    if res.get("code") != 0:
        raise RuntimeError(f"Bilibili API error for {bvid}: {res.get('message')}")
    d = res["data"]
    st = d.get("stat", {})
    pub_ts = int(d.get("pubdate", 0))
    pub_date = dt.datetime.fromtimestamp(pub_ts).strftime("%Y-%m-%d %H:%M") if pub_ts else ""
    return {
        "bvid": d["bvid"],
        "title": (d.get("title") or "").strip(),
        "author": (d.get("owner") or {}).get("name", ""),
        "pubDate": pub_date,
        "duration": int(d.get("duration", 0)),
        "view": int(st.get("view", 0)),
        "like": int(st.get("like", 0)),
        "coin": int(st.get("coin", 0)),
        "favorite": int(st.get("favorite", 0)),
        "reply": int(st.get("reply", 0)),
        "share": int(st.get("share", 0)),
        "danmaku": int(st.get("danmaku", 0)),
    }


def compute_scores(stars: int, forks: int, bili: dict) -> tuple[dict, dict]:
    corr_g = 1.0 if stars <= 0 else min(1.0, (30000.0 + stars) / (2.0 * stars))
    gh_score = round((stars * 10 + forks * 25) * corr_g)

    view = int(bili.get("view", 0))
    corr_a = 1.0 if view <= 0 else min(1.0, (100000.0 + view) / (2.0 * view))
    bili_score = round(
        view * corr_a
        + int(bili.get("like", 0)) * 10
        + int(bili.get("coin", 0)) * 20
        + int(bili.get("favorite", 0)) * 20
        + int(bili.get("reply", 0)) * 30
        + int(bili.get("share", 0)) * 20
        + int(bili.get("danmaku", 0)) * 10
    )
    scores = {"github": gh_score, "bilibili": bili_score, "total": gh_score + bili_score}
    mults = {
        "corrG": round(corr_g, 3),
        "corrA": round(corr_a, 3),
        "star": 10,
        "fork": 25,
        "like": 10,
        "coin": 20,
        "favorite": 20,
        "reply": 30,
        "share": 20,
        "danmaku": 10,
    }
    return scores, mults


def cmd_discover(args: argparse.Namespace) -> None:
    q = urllib.parse.quote(args.query)
    url = f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page={args.limit}"
    data = http_json(url, gh_headers())
    rows = []
    for it in data.get("items", []):
        repo = it["full_name"]
        rows.append(
            {
                "name": it["name"],
                "repo": repo,
                "stars": it["stargazers_count"],
                "forks": it["forks_count"],
                "lang": it.get("language") or "Multi",
                "license": (it.get("license") or {}).get("spdx_id") or "Open Source",
                "updatedAt": (it.get("pushed_at") or "")[:10],
                "description": (it.get("description") or "").strip(),
            }
        )
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps({"query": args.query, "items": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Discovered {len(rows)} repos -> {out_p}")
    for i, r in enumerate(rows, 1):
        print(f"  {i:2d}. {r['repo']:34s} | ★ {r['stars']:>6} | {r['lang']:10s} | upd {r['updatedAt']}")


def cmd_score(args: argparse.Namespace) -> None:
    src = json.loads(Path(args.input).read_text(encoding="utf-8"))
    main_items = []
    for raw in src.get("mainRank", []):
        item = dict(raw)
        if not args.offline and item.get("repo"):
            gh = fetch_github_repo(item["repo"])
            item.update({k: v for k, v in gh.items() if v != "" and v is not None})
            time.sleep(0.2)
        bili = dict(item.get("bili") or {})
        if not args.offline and bili.get("bvid"):
            try:
                bili.update(fetch_bili_video(bili["bvid"]))
                time.sleep(0.25)
            except Exception as exc:
                print(f"[WARN] Bili fetch failed for {item.get('name')} ({bili.get('bvid')}): {exc}")
        item["bili"] = bili
        scores, mults = compute_scores(int(item.get("stars", 0)), int(item.get("forks", 0)), bili)
        item["scores"] = scores
        item["multipliers"] = mults
        main_items.append(item)

    # Sort descending by total score and assign final rank + single-dim sub-ranks
    main_items.sort(key=lambda x: (-x["scores"]["total"], -x.get("stars", 0)))
    star_order = {x["id"]: i + 1 for i, x in enumerate(sorted(main_items, key=lambda r: -r.get("stars", 0)))}
    view_order = {x["id"]: i + 1 for i, x in enumerate(sorted(main_items, key=lambda r: -r["bili"].get("view", 0)))}
    fav_order = {x["id"]: i + 1 for i, x in enumerate(sorted(main_items, key=lambda r: -r["bili"].get("favorite", 0)))}

    for idx, item in enumerate(main_items, 1):
        item["rank"] = idx
        item["subRanks"] = {
            "star": star_order[item["id"]],
            "view": view_order[item["id"]],
            "favorite": fav_order[item["id"]],
        }
        # Default Zhoukan clip duration by tier if not already set
        if not item.get("clipSec"):
            item["clipSec"] = 30.0 if idx <= 3 else (25.5 if idx <= 8 else 22.0)

    # Enrich OSS appendix items with latest GitHub commit date (commits.atom)
    appendix_pages = src.get("appendixPages", [])
    if not args.offline:
        for page in appendix_pages:
            if page.get("kind") != "oss_no_video":
                continue
            for ap in page.get("items", []):
                if ap.get("repo") and "/" in ap["repo"]:
                    dt_str = fetch_github_updated_atom(ap["repo"])
                    if dt_str:
                        ap["updatedAt"] = dt_str

    result = dict(src)
    result["collectedAt"] = dt.date.today().isoformat()
    result["mainRank"] = main_items
    result["appendixPages"] = appendix_pages

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[OK] Scored {len(main_items)} main items -> {out_p}")
    for it in main_items:
        print(
            f"  #{it['rank']:02d} {it['name']:16s} | Total {it['scores']['total']:>7,} "
            f"(GH {it['scores']['github']:>7,} + Bili {it['scores']['bilibili']:>7,}) | "
            f"★{it['stars']:>6,} | upd {it.get('updatedAt', 'N/A')}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="VideoForge OSS Scout & Dual-Dimension Scorer")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_disc = sub.add_parser("discover", help="Search GitHub repositories by domain query")
    p_disc.add_argument("--query", required=True, help="GitHub search query")
    p_disc.add_argument("--limit", type=int, default=20)
    p_disc.add_argument("--out", default="")
    p_disc.set_defaults(func=cmd_discover)

    p_score = sub.add_parser("score", help="Enrich and score a candidates JSON into ranked_data.json")
    p_score.add_argument("--input", required=True, help="Input candidates/ranked JSON")
    p_score.add_argument("--out", required=True, help="Output ranked_data.json")
    p_score.add_argument("--offline", action="store_true", help="Recalculate formula without network fetches")
    p_score.set_defaults(func=cmd_score)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
