#!/usr/bin/env python3
"""
media-scout — Multi-Source Video / Image / SFX Search CLI for AI Agents (AGPL-3.0).

Searches across 12 curated media sources (video, PNG/GIF, SFX), returns clean links + metadata +
explicit copyright/commercial license tags, ready to hand straight to `captae` for downloading.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

from adapters import ADAPTERS, run_search  # noqa: E402
from env_loader import ENV_SPECS, is_configured, load_config, mask_secret  # noqa: E402
from licenses import LICENSES, license_dict  # noqa: E402

BADGE_ZH = {
    "FREE_COMMERCIAL": "✅ 免费可商用",
    "NON_COMMERCIAL": "⚠️ 仅限非商用",
    "RIGHTS_RESERVED": "⚠️ 版权归原作者/平台",
}


def cmd_search(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.env) if args.env else None)
    site_list = [s.strip() for s in args.site.split(",") if s.strip()] if args.site else None
    if site_list:
        unknown = [s for s in site_list if s not in ADAPTERS]
        if unknown:
            print(f"[x] 未知站点: {', '.join(unknown)}。可用站点: {', '.join(ADAPTERS.keys())}", file=sys.stderr)
            return 2

    results = run_search(
        args.query,
        media_type=args.type,
        sites=site_list,
        limit=args.limit,
        commercial_only=args.commercial_only,
        cfg=cfg,
    )

    if args.json:
        payload = {
            "query": args.query,
            "media_type": args.type,
            "commercial_only": args.commercial_only,
            "sites_searched": len(results),
            "total_items": sum(len(r.items) for r in results),
            "results": [r.to_dict() for r in results],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"# Media Scout 搜索结果：`{args.query}`（类型: {args.type} | 仅商用: {args.commercial_only}）\n")
    for res in results:
        lic = LICENSES[res.site]
        badge = BADGE_ZH.get(lic.risk_badge, lic.risk_badge)
        print(f"## {lic.display_name} (`{res.site}`) — {badge}")
        print(f"- **许可协议**：{lic.license_name}（{lic.summary_zh}）")
        print(f"- **搜索直达**：{res.search_url}")
        if res.note:
            print(f"- **状态提示**：`{res.status}` — {res.note}")
        if not res.items:
            print()
            continue
        print()
        print("| # | 标题 | 时长/规格 | 链接（可直接交给 captae / 浏览器） |")
        print("|---|---|---|---|")
        for idx, it in enumerate(res.items, 1):
            meta = " / ".join(x for x in (it.duration, it.resolution, it.author) if x) or "-"
            captae_link = it.direct_url or it.url
            title_clean = it.title.replace("|", " ").replace("\n", " ")[:60]
            link_col = f"{captae_link}"
            if it.direct_url and it.url and it.direct_url != it.url:
                link_col = f"直链: {it.direct_url} · 页面: {it.url}"
            print(f"| {idx} | {title_clean} | {meta} | {link_col} |")
        print()
    return 0


def cmd_licenses(args: argparse.Namespace) -> int:
    if args.json:
        print(json.dumps({k: license_dict(k) for k in LICENSES}, ensure_ascii=False, indent=2))
        return 0
    print("| 站点 ID | 网站 | 类型 | 商用 | 署名 | 许可协议 | 说明 |")
    print("|---|---|---|:---:|:---:|---|---|")
    for sid, lic in LICENSES.items():
        com = "✅ 可商用" if lic.commercial_ok else "❌ 不可/需授权"
        attr = "需署名" if lic.attribution_required else "免署名"
        print(f"| `{sid}` | {lic.display_name} | {lic.media_type} | {com} | {attr} | {lic.license_name} | {lic.summary_zh} |")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.env) if args.env else None)
    print("Media Scout .env 配置体检（不会打印真实密钥）\n")
    print("| 配置项 | 对应站点 | 类型 | 状态 | 说明 |")
    print("|---|---|---|---|---|")
    for spec in ENV_SPECS:
        k = spec["key"]
        val = cfg.get(k, "")
        status = f"✓ 已配置 ({mask_secret(val)})" if is_configured(val) else "— 未配置（可选/按需）"
        print(f"| `{k}` | {spec['site']} | {spec['kind']} | {status} | {spec['desc']} |")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="media-scout",
        description="AI Agent 多源视频/图片/音效素材搜索 CLI（只查链接+许可，下载交 captae）",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("search", help="按关键词并发搜索多站素材链接与许可")
    sp.add_argument("query", help="搜索关键词（英文站推荐英文词，B站/SOOGIF/33台词用中文词）")
    sp.add_argument("-t", "--type", choices=("all", "video", "image", "sfx"), default="video",
                    help="素材类型（默认 video）")
    sp.add_argument("-s", "--site", help="指定单个或多个站点（逗号分隔），如 bilibili,mixkit_video,youtube")
    sp.add_argument("-n", "--limit", type=int, default=5, help="每站返回条数（默认 5）")
    sp.add_argument("--commercial-only", action="store_true", help="仅搜索免费可商用站点（过滤非商用与版权受限源）")
    sp.add_argument("--json", action="store_true", help="输出结构化 JSON（供大模型/脚本解析）")
    sp.add_argument("--env", help="指定自定义 .env 文件路径")
    sp.set_defaults(func=cmd_search)

    lp = sub.add_parser("licenses", help="查看 12 个站点的版权许可与商用风险总表")
    lp.add_argument("--json", action="store_true")
    lp.set_defaults(func=cmd_licenses)

    dp = sub.add_parser("doctor", help="检查 .env API Key / Cookie / 代理配置状态")
    dp.add_argument("--env", help="指定自定义 .env 文件路径")
    dp.set_defaults(func=cmd_doctor)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
