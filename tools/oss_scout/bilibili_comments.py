#!/usr/bin/env python3
"""
VideoForge · cap-oss-scout · Bilibili Comment Miner & Seed Harvester
Fetches top/hot comments from a seed Bilibili video (BV/AV), extracts viewer-recommended
software/GitHub projects, GitHub repo mentions, and punchy audience quotes for the
`vf-oss-rank` (大肥鱼开源榜) OP Origin scene.

Usage:
  python tools/oss_scout/bilibili_comments.py BV1e5CwzXEzc --out work/snipaste/comments.json
  python tools/oss_scout/bilibili_comments.py BV1e5CwzXEzc --pages 4 --keywords "SnowShot,PixPin,Flameshot,ShareX"
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

GITHUB_REPO_RE = re.compile(r"(?:github\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]{2,})")
# Match ASCII software names even when typed lowercase right next to Chinese text (e.g. "感觉不如snowshot", "我推荐一下pixpin")
TOOL_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_/.-])([A-Za-z][A-Za-z0-9_-]{2,24})(?![A-Za-z0-9_/.-])")


def fetch_json(url: str, referer: str = "https://www.bilibili.com/", timeout: int = 15, cookie: str = "") -> dict:
    import os
    ck = cookie.strip() or os.environ.get("BILIBILI_COOKIE", "").strip() or "buvid3=00000000-0000-4000-8000-000000000000infoc"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Referer": referer, "Origin": "https://www.bilibili.com", "Cookie": ck},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def get_video_info(bvid: str, cookie: str = "") -> dict:
    data = fetch_json(
        f"https://api.bilibili.com/x/web-interface/view?bvid={urllib.parse.quote(bvid)}",
        cookie=cookie,
    )
    if data.get("code") != 0:
        raise RuntimeError(f"Bilibili view API error for {bvid}: {data.get('message')}")
    v = data["data"]
    return {
        "bvid": v["bvid"],
        "aid": v["aid"],
        "title": v["title"],
        "author": v.get("owner", {}).get("name", ""),
        "pubdate": v.get("pubdate", 0),
        "duration": v.get("duration", 0),
        "stat": v.get("stat", {}),
    }


def fetch_comments(aid: int, max_pages: int = 5, sort_mode: int = 2, cookie: str = "") -> list[dict]:
    """
    Fetch comments via Bilibili cursor endpoint `x/v2/reply/main` (mode=3 hot, falls back to x/v2/reply).
    Automatically expands sub-replies via `x/v2/reply/reply` when a root thread has >3 sub-replies.
    """
    comments: list[dict] = []
    seen_rpids: set[int] = set()

    def collect(item: dict, is_sub: bool = False) -> None:
        rpid = int(item.get("rpid", 0))
        if not rpid or rpid in seen_rpids:
            return
        seen_rpids.add(rpid)
        comments.append(
            {
                "rpid": rpid,
                "user": (item.get("member") or {}).get("uname", "匿名观众"),
                "like": int(item.get("like", 0)),
                "ctime": int(item.get("ctime", 0)),
                "isSub": is_sub,
                "text": ((item.get("content") or {}).get("message") or "").strip(),
            }
        )

    next_cursor = 0
    for page in range(1, max_pages + 1):
        url = f"https://api.bilibili.com/x/v2/reply/main?type=1&oid={aid}&mode=3&next={next_cursor}&ps=20"
        try:
            res = fetch_json(url, cookie=cookie)
        except Exception as exc:
            print(f"[WARN] Page {page} fetch failed: {exc}")
            break
        if res.get("code") != 0:
            print(f"[WARN] Reply API page {page} code={res.get('code')} msg={res.get('message')}")
            break
        data_obj = res.get("data") or {}
        replies = data_obj.get("replies") or []
        if not replies:
            break

        for r in replies:
            collect(r, is_sub=False)
            embedded_subs = r.get("replies") or []
            for sub in embedded_subs:
                collect(sub, is_sub=True)
            # Expand remaining sub-replies when root has more than embedded preview
            if int(r.get("rcount", 0)) > len(embedded_subs) and cookie.strip():
                try:
                    sub_res = fetch_json(
                        f"https://api.bilibili.com/x/v2/reply/reply?type=1&oid={aid}&root={r['rpid']}&pn=1&ps=20",
                        cookie=cookie,
                    )
                    if sub_res.get("code") == 0:
                        for s2 in (sub_res.get("data") or {}).get("replies") or []:
                            collect(s2, is_sub=True)
                    time.sleep(0.18)
                except Exception:
                    pass

        cursor_obj = data_obj.get("cursor") or {}
        if cursor_obj.get("is_end"):
            break
        nxt = cursor_obj.get("next")
        if nxt is None or nxt == next_cursor:
            break
        next_cursor = nxt
        time.sleep(0.32)

    comments.sort(key=lambda c: (-c["like"], -c["ctime"]))
    return comments


def mine_mentions(comments: list[dict], extra_keywords: list[str]) -> dict:
    repo_counter: collections.Counter[str] = collections.Counter()
    token_counter: collections.Counter[str] = collections.Counter()
    keyword_hits: dict[str, list[dict]] = {kw: [] for kw in extra_keywords}

    stop_words = {
        "windows", "macos", "linux", "android", "github", "gitee", "bilibili", "python",
        "rust", "electron", "webview", "webview2", "http", "https", "url", "api", "ocr",
        "gif", "png", "jpg", "mp4", "exe", "dmg", "apk", "pro", "vip", "free", "app",
        "bug", "bugs", "cpu", "gpu", "ram", "gui", "cli", "com", "org", "net", "www",
    }

    # Case-insensitive canonical display map
    canon: dict[str, str] = {}
    for c in comments:
        txt = c["text"]
        repos_found = GITHUB_REPO_RE.findall(txt)
        for m in repos_found:
            if "/" in m and not m.lower().startswith(("http/", "www/")):
                repo_counter[m] += 1
        # Strip Bilibili reply headers (@user), [emoji] tags (e.g. [doge]), URLs, and owner/repo spans
        cleaned = re.sub(r"回复\s*@[^\s:：]+[:：]?", " ", txt)
        cleaned = re.sub(r"@[^\s:：,，。!！?？]+", " ", cleaned)
        cleaned = re.sub(r"\[[^\]\n]{1,18}\]", " ", cleaned)
        cleaned = re.sub(r"https?://\S+", " ", cleaned)
        cleaned = GITHUB_REPO_RE.sub(" ", cleaned)
        seen_in_comment: set[str] = set()
        for tok in TOOL_TOKEN_RE.findall(cleaned):
            low_tok = tok.lower()
            if low_tok in stop_words or low_tok in seen_in_comment or low_tok.isdigit():
                continue
            seen_in_comment.add(low_tok)
            if low_tok not in canon or (any(ch.isupper() for ch in tok) and not any(ch.isupper() for ch in canon[low_tok])):
                canon[low_tok] = tok
            token_counter[low_tok] += 1
        low = txt.lower()
        for kw in extra_keywords:
            if kw.lower() in low:
                keyword_hits[kw].append({"user": c["user"], "like": c["like"], "text": txt})

    # Restore nice casing for topToolTokens
    top_tokens = [(canon.get(k, k), cnt) for k, cnt in token_counter.most_common(30)]

    # Pick concise, high-signal viewer quotes (10..70 chars) for OP Origin cards
    spicy_quotes = [
        {"user": f"@{c['user']}", "like": c["like"], "text": c["text"].replace("\n", " ")}
        for c in comments
        if 10 <= len(c["text"]) <= 78 and not c["text"].startswith("回复 @")
    ][:12]

    return {
        "topRepoMentions": repo_counter.most_common(20),
        "topToolTokens": top_tokens,
        "keywordCounts": {k: len(v) for k, v in keyword_hits.items()},
        "keywordSamples": {k: v[:3] for k, v in keyword_hits.items() if v},
        "suggestedOriginQuotes": spicy_quotes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Mine Bilibili comment section for OSS ranking candidates & quotes.")
    parser.add_argument("bvid", help="Seed Bilibili BV ID (e.g. BV1e5CwzXEzc)")
    parser.add_argument("--pages", type=int, default=4, help="Max comment pages to fetch (default: 4)")
    parser.add_argument("--keywords", default="", help="Comma-separated tool/project names to count mentions")
    parser.add_argument("--out", default="", help="Output JSON path")
    args = parser.parse_args()

    bvid = args.bvid.strip()
    if "BV" in bvid:
        m = re.search(r"(BV[0-9A-Za-z]+)", bvid)
        if m:
            bvid = m.group(1)

    video = get_video_info(bvid)
    comments = fetch_comments(video["aid"], max_pages=args.pages)
    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    mined = mine_mentions(comments, keywords)

    payload = {
        "seedVideo": video,
        "commentCount": len(comments),
        "mining": mined,
        "comments": comments,
    }

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Saved {len(comments)} comments + mined signals -> {out_path}")
    else:
        print(json.dumps({"seedVideo": video, "commentCount": len(comments), "mining": mined}, ensure_ascii=False, indent=2))

    print("\nTop mentioned tool tokens:")
    for tok, cnt in mined["topToolTokens"][:12]:
        print(f"  {tok:20s} x{cnt}")


if __name__ == "__main__":
    main()
