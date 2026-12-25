#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rec2video — 一段录屏 → 一条能发布的介绍片。

一条命令串起整条流水线：体检录屏 → 按文案配音 → 按旁白时长反剪画面 →
点击推镜与音效 → 中文字幕 → BGM 混音 → 多尺寸封面。

    python scripts/rec2video.py new   ~/Videos/demo.mp4 --repo https://github.com/you/proj
    python scripts/rec2video.py build <skill>/demo/project.json

工程统一建在 <本 skill 目录>/<名字>/（可用 REC2VIDEO_PROJECTS 改根），
工程、切片、成片、封面都在那一个文件夹里，不落到调用时的当前目录。

子命令
    doctor   体检环境（ffmpeg / 配音 CLI / BGM 站 / 封面引擎）
    ls       列出 projects/ 下所有工程（成片时长、体积、标题）
    new      建工程：探测录屏、抽带时间戳联系表、写 project.json 预设
    script   把 txt 文案（一行一段）灌进 project.json，并验首句是不是标题原句
    hook     只验这一条：首句就是发布标题（title / 字面重合≥85% / 数字全落 / 项目名）
    info     看录屏参数 + 抽帧
    tts      配音 + 时间轴
    subs     只重出字幕（ass 烧录版 + srt 外挂版）
    plan     按配音时长生成取材骨架 plan.json
    cut      按 plan.json 反剪画面，并把推镜点换算进 project.json
    bgm      配 BGM：本地曲子，或 go-music-dl（没有服务就现场拉一个）
    build    配音 →（可选）反剪 →（可选）配乐 → 渲染成片
    check    交付前自检
    cover    默认生成四种比例的封面（playwright 截 HTML）

本仓库只管编排与渲染，能力都调外部：
  配音 → latent-media 的 latent.py（不在本仓库里）
  配乐 → go-music-dl（有服务就用服务；没服务就下官方 release 到本地起临时实例），
         或者你自己给的曲子
  封面 → playwright 截本仓库的 HTML 模板
硬依赖只有 PATH 里的 ffmpeg / ffprobe。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PY = sys.executable

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(ROOT) not in sys.path:
    sys.path.insert(1, str(ROOT))
import musicdl  # noqa: E402
import delivery  # noqa: E402
import hookcheck  # noqa: E402  同目录的「首句是不是标题原句」校验


# ---------------------------------------------------------------- 小工具

def die(msg: str) -> None:
    print(f"[x] {msg}", file=sys.stderr)
    raise SystemExit(1)


def say(msg: str) -> None:
    print(msg, flush=True)


def tool(script: str, *args, capture: bool = False, py: str | None = None) -> str:
    """调同目录或上级 tools/ 下的子脚本：capture=True 时返回 stdout，否则透给终端。"""
    target = (HERE / script) if (HERE / script).is_file() else (ROOT / script)
    cmd = [py or PY, str(target), *[str(a) for a in args]]
    if capture:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            die(f"{script} 失败\n{(p.stderr or p.stdout)[-1500:]}")
        return p.stdout
    p = subprocess.run(cmd)
    if p.returncode != 0:
        die(f"{script} 失败（见上方报错）")
    return ""


def probe(path: Path) -> dict:
    p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json",
                        "-show_format", "-show_streams", str(path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        die(f"ffprobe 读不了 {path}（ffmpeg 装了吗？）\n{p.stderr[-400:]}")
    d = json.loads(p.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        die(f"{path} 里没有视频流")
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    return {"w": int(v["width"]), "h": int(v["height"]),
            "fps": round(float(num) / float(den or 1), 3),
            "duration": round(float(d["format"].get("duration", 0)), 3),
            "codec": v.get("codec_name"), "size": int(d["format"].get("size") or 0)}


def load(p: Path) -> dict:
    if not p.is_file():
        die(f"找不到 {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def save(p: Path, d: dict) -> None:
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def auto_crop(info: dict) -> str:
    """整幅要是 16:9 就不用裁；否则给一个居中 16:9 的裁切区。"""
    w, h = info["w"], info["h"]
    if abs(w / h - 16 / 9) < 0.006:
        return ""
    if w * 9 / 16 <= h:
        ch = round(w * 9 / 16)
        return f"{w}:{ch}:0:{(h - ch) // 2}"
    cw = round(h * 16 / 9)
    return f"{cw}:{h}:{(w - cw) // 2}:0"


def gh_meta(url: str) -> dict | None:
    m = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+)", url or "")
    if not m:
        return None
    owner, repo = m.group(1), m.group(2).removesuffix(".git")
    req = urllib.request.Request(f"https://api.github.com/repos/{owner}/{repo}",
                                 headers={"User-Agent": "rec2video/1.0",
                                          "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        say(f"[!] 抓仓库信息失败（{exc}），封面/片尾标版自己填")
        return None
    lic = (d.get("license") or {}).get("spdx_id") or ""
    return {"owner": owner, "repo": d.get("name") or repo, "url": f"github.com/{owner}/{repo}",
            "stars": d.get("stargazers_count") or 0, "desc": d.get("description") or "",
            "lang": d.get("language") or "", "license": lic,
            "forks": d.get("forks_count") or 0}


def parse_script(path: Path) -> list[dict]:
    """一行一段。`[轻笑]` 这类方括号保留给 TTS，字幕里去掉。"""
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("#")]
    if not lines:
        die(f"{path} 里没有可用文案（一行一段）")
    return [{"tts": ln, "sub": re.sub(r"\[[^\]]+\]", "", ln).strip()} for ln in lines]


# ---------------------------------------------------------------- doctor

def cmd_doctor(a) -> None:
    ok = True
    say(f"python   {sys.version.split()[0]}  ({sys.executable})")
    for t in ("ffmpeg", "ffprobe"):
        got = shutil.which(t)
        if not got:
            say(f"{t:8s} ✗ 不在 PATH")
            ok = False
            continue
        line = subprocess.run([t, "-version"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace").stdout.splitlines()
        say(f"{t:8s} ✓ {got}\n         {line[0][:90] if line else ''}")

    # 配音：能力在 latent-media，这里只确认它的 CLI 和 key 状态
    cli = latent_cli()
    if cli:
        say(f"配音CLI  ✓ {cli}")
        p = subprocess.run([PY, cli, "keys"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        try:
            info = json.loads(p.stdout)          # keys 输出的是格式化 JSON
            audio = info.get("audio") or "(未配置)"
            if audio == "(未配置)":
                say("配音key  ✗ 没配 —— `rec2video.py key lat_tk_xxx`")
                ok = False
            else:
                say(f"配音key  ✓ {audio}  ({info.get('file')})")
        except Exception:  # noqa: BLE001
            say("配音key  ? 读不到状态，跑 `latent.py doctor` 看")
    else:
        say("配音CLI  ✗ 没有 latent-media —— 配音靠它做：\n"
            "         git clone https://github.com/guohuiyuan/latent-media ~/.workbuddy/skills/latent-media")
        ok = False

    base = os.environ.get("MUSIC_BASE")
    local_bin = musicdl.find_bin()
    if base and _music_up(base):
        try:
            n = len(json.loads(tool("bgm.py", "--base", base, "search", "lofi",
                                    "--json", capture=True)).get("rows", []))
            say(f"音乐站    ✓ {base}  返回 {n} 条候选")
        except SystemExit:
            say(f"音乐站    ✗ {base} 能开首页但搜不出东西，再看看")
    elif local_bin:
        say(f"音乐站    – 没在跑。本地有 music-dl：{local_bin}\n"
            "         要配乐时会自己起一个临时实例（只听 127.0.0.1），用完关掉")
    else:
        say("音乐站    – 没在跑，本地也没装 music-dl。\n"
            "         第一次配乐会从 GitHub release 下一个（约 13 MB，缓存在用户目录）；\n"
            "         不想联网就 `--file` 给自己的曲子，或加 `--no-local` 关掉自动安装")

    sfx_dir = ROOT.parent / "public" / "sfx"
    sfx_wavs = sorted(sfx_dir.glob("*.wav")) if sfx_dir.is_dir() else []
    if len(sfx_wavs) >= 10:
        say(f"音效库    ✓ {sfx_dir}（{len(sfx_wavs)} 声防撞车音效就绪）")
    else:
        say(f"音效库    – {sfx_dir} 只有 {len(sfx_wavs)} 声（运行 `npm run sfx:gen` 生成全套 10 声）")

    py = python_for_cover()
    if py:
        say(f"封面      ✓ playwright 可用（{py}）")
    else:
        say("封面      ✗ 缺 playwright：pip install playwright（复用本机 Edge，不用下 chromium）")
    say("\n环境" + ("就绪，可以开录了。" if ok else "有缺口，先补齐再往下。"))


def latent_cli() -> str | None:
    """优先调用 VideoForge 内置 tools/latent_media.py，兼容外部 LATENT_CLI。"""
    for c in (os.environ.get("LATENT_CLI"),
              str(Path(__file__).resolve().parents[1] / "latent_media.py"),
              str(Path.home() / ".workbuddy" / "skills" / "latent-media" / "scripts" / "latent.py"),
              shutil.which("latent.py"), shutil.which("latent")):
        if c and Path(str(c)).is_file():
            return str(c)
    return None


def need_latent() -> str:
    cli = latent_cli()
    if cli:
        return cli
    die("配音要用 latent-media（本仓库不内置 TTS）：\n"
        "    git clone https://github.com/guohuiyuan/latent-media ~/.workbuddy/skills/latent-media\n"
        "    或设 LATENT_CLI=/path/to/latent.py")


def cmd_key(a) -> None:
    """key 归 latent-media 管，这里只是转调它的 keys 命令写进它自己的 keys.env。"""
    cli = need_latent()
    p = subprocess.run([PY, cli, "keys", "--audio", a.token.strip()],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        die(f"写 key 失败：\n{(p.stderr or p.stdout)[-800:]}")
    try:
        info = json.loads(p.stdout)
        say(f"[+] key 已交给 latent-media：{info.get('file')}  audio={info.get('audio')}")
    except Exception:  # noqa: BLE001
        say("[+] key 已写入 latent-media 的 keys.env")
    say("    接着 `rec2video.py build` 就能配音了")


# ---------------------------------------------------------------- new

FRAME = {"w": 1560, "h": 878, "radius": 20, "bg": ["0f1324", "2b3358"],
         "ramp_in": 0.42, "hold": 1.15, "ramp_out": 0.55}

def projects_root() -> Path:
    """工程建在本 skill 目录下：<skill>/<名字>/，可用 REC2VIDEO_PROJECTS 覆盖。

    一条片子的工程、切片、成片、封面都在同一个文件夹内；不跟着调用时的 cwd 乱跑。
    """
    env = os.environ.get("REC2VIDEO_PROJECTS", "").strip()
    if env:
        root = Path(env).expanduser()
    else:
        root = Path(__file__).resolve().parent.parent
    root.mkdir(parents=True, exist_ok=True)
    return root


def cmd_ls(a) -> None:
    """列出 projects/ 下的所有工程：成片时长、体积、段数、标题。"""
    root = projects_root()
    say(f"[i] 工程根 {root}")
    rows = []
    for pj in sorted(root.glob("*/project.json")):
        base = pj.parent
        proj = load(pj)
        out = base / "out" / f"{proj.get('name') or base.name}.mp4"
        if out.is_file():
            dur = f"{probe(out)['duration']:5.1f}s"
            size = f"{out.stat().st_size / 1048576:4.1f}MB"
        else:
            dur, size = "   —  ", "   —  "
        seg = len(proj.get("segments") or [])
        rows.append((base.name, dur, size, f"{seg:2d} 段", (proj.get("title") or "(无标题)")[:44]))
    if not rows:
        say("   还没有工程")
        return
    w = max(len(r[0]) for r in rows)
    for name, dur, size, seg, title in rows:
        say(f"   {name:<{w}}  {dur}  {size}  {seg}  {title}")
    say(f"\n   共 {len(rows)} 条；单项用 ls {root / rows[0][0]}")


def cmd_new(a) -> None:
    src = Path(a.src).expanduser().resolve()
    if not src.is_file():
        die(f"找不到录屏 {src}")
    info = probe(src)
    name = a.name or re.sub(r"[^\w\u4e00-\u9fff-]+", "-", src.stem)[:40] or "video"
    if a.dir:
        d = Path(a.dir).expanduser()
        out_dir = (d if d.is_absolute() else projects_root() / d).resolve()
    else:
        out_dir = (projects_root() / name).resolve()
    pj = out_dir / "project.json"
    if pj.exists() and not a.force:
        die(f"{pj} 已存在（改参数重来加 --force）")
    out_dir.mkdir(parents=True, exist_ok=True)

    say(f"[i] {src.name}  {info['w']}x{info['h']}  {info['fps']:g}fps  "
        f"{info['duration']:.1f}s  {info['size'] / 1048576:.1f}MB")
    step = 15 if info["duration"] <= 600 else 30
    tool("screencut.py", "scan", src, "-o", out_dir / "scan", "--step", step)

    crop = auto_crop(info)
    W, H = 1920, 1080
    layout = getattr(a, "layout", None) or "full"
    fw, fh = (W, H) if layout == "full" else ((1760, 990) if layout == "studio" else (FRAME["w"], FRAME["h"]))
    fx, fy = (0, 0) if layout == "full" else ((W - fw) // 2, (H - fh) // 2 if layout == "studio" else 56)
    proj = {
        "name": name,
        "title": a.title or "",
        "repo": a.repo or "",
        "mode": "short" if info["duration"] <= 150 else "long",
        "video": {"src": str(src), "layout": layout, "trim_head": 0, "crop": crop,
                  "stretch_to_voice": True,
                  "ramp_in": 0.38, "hold": 1.25, "ramp_out": 0.48,
                  "frame": {"w": fw, "h": fh, "x": fx, "y": fy, "radius": 0 if layout == "full" else 18,
                            "bg": ["0f172a", "1e293b"]}},
        "voice": {"provider": "latent", "voice": a.voice, "gap": 0.24, "gain_db": 0, "loudnorm": True},
        "segments": [],
        "zooms": [],
        "cards": [],
        "caption": {"start": "", "end": "", "start_at": 0.3, "start_until": 4.4,
                    "end_at": 0},
        "subtitle": {"font": "Microsoft YaHei", "size": 52, "margin_v": 54, "wrap": 16},
        "bgm": {"src": "", "volume": 0.10, "duck": False},
        "sfx": {"enabled": True, "auto": True, "gain": 0.72, "min_gap": 0.35, "repeat_scale": 0.65, "cues": []},
        "output": {"w": W, "h": H, "fps": 30, "crf": 17, "supersample": 1.5, "sharpen": True, "encoder": "auto"},
    }
    meta = gh_meta(a.repo) if a.repo else None
    if meta:
        proj["cover"] = {"repo_url": a.repo, "template": "repo-page"}
        say(f"[i] 仓库 {meta['url']}  ★{meta['stars']}  {meta['lang']}  {meta['license']}（全平台合规：网址不烧画面，仅用于封面/简介）")

    if a.script:
        proj["segments"] = parse_script(Path(a.script).expanduser())
        say(f"[i] 文案 {len(proj['segments'])} 段（来自 {a.script}）")
    save(pj, proj)

    say(f"\n[+] {pj}")
    say(f"    crop={crop or '(整幅)'}  画框 {fw}x{fh}@{(W - fw) // 2},56  "
        f"配音 {a.voice}  模式 {proj['mode']}")
    say(f"    联系表 {out_dir / 'scan'}（每格烧了原片绝对时间，先看它）")
    if not proj["segments"]:
        say("\n下一步：**先把发布标题写进 title**（口播第一段就是它本身，照抄），再写文案")
        say(f"    python scripts/rec2video.py script {pj} narration.txt --title \"好家伙！...\"")
    if not proj.get("title"):
        say("    [!] title 还空着：没有标题，首句照念就没法校验（script / hook 会报 ✗）")
    say(f"    先写 out/{name}/publish.md（# 标题、简介、#话题），再运行 cover 和 build。")


# ---------------------------------------------------------------- 各项 stage

def cmd_script(a) -> None:
    pj = Path(a.project).resolve()
    proj = load(pj)
    if getattr(a, "title", None):
        proj["title"] = a.title.strip()
    proj["segments"] = parse_script(Path(a.txt).expanduser())
    save(pj, proj)
    say(f"[+] {len(proj['segments'])} 段已写入 {pj.name}")
    for i, s in enumerate(proj["segments"], 1):
        say(f"    {i:>2}. {s['sub'][:38]}")
    report_hook(proj, pj)


def report_hook(proj: dict, pj: Path | None = None, title: str | None = None) -> bool:
    """当场验一遍：第一句是不是发布标题原句。"""
    res = hookcheck.check(proj, title)
    say("")
    say("文案  首句 = 标题")
    for line in hookcheck.render(res):
        say(line)
    if not res["ok"]:
        tip = ("      → 先把发布标题写进 project.json 的 title（或 script --title），首句照抄它"
               if not res["title"]
               else "      → 把标题原句整句抄进 narration.txt 第 1 行（句首只加 [笑]），别改写")
        say(tip)
    return bool(res["ok"])


def cmd_hook(a) -> None:
    pj = Path(a.project).resolve()
    proj = load(pj)
    if not report_hook(proj, pj, getattr(a, "title", None)):
        raise SystemExit(2)


def cmd_info(a) -> None:
    tool("render.py", "probe", a.project, "--every", a.every)


def cmd_tts(a) -> None:
    args = ["tts", a.project] + (["--force"] if a.force else [])
    tool("render.py", *args)


def cmd_subs(a) -> None:
    """只重出字幕（改字号/位置/文案后立刻看效果，不用等渲染）。"""
    pj = Path(a.project).resolve()
    tool("render.py", "subs", pj)
    proj = load(pj)
    segs = proj.get("segments") or []
    sub = proj.get("subtitle") or {}
    say(f"[i] 字幕 {len(segs)} 条  {sub.get('font', 'Microsoft YaHei')} {sub.get('size', 46)}px"
        f"  margin_v={sub.get('margin_v', 46)}")
    say(f"    {pj.parent / 'work' / 'subs.ass'}   （烧进画面）")
    say(f"    {pj.parent / 'work' / 'subs.srt'}   （外挂投稿）")


def cmd_plan(a) -> None:
    pj = Path(a.project).resolve()
    proj = load(pj)
    if not (pj.parent / "work" / "timeline.json").is_file():
        die("还没有配音时间轴，先跑 tts（先配音、再剪画面，顺序不能反）")
    args = ["plan", "-p", pj] + (["--crop", a.crop] if a.crop else [])
    if a.force:
        args.append("--force")
    tool("screencut.py", *args)
    # 顺手把「取材上限」放宽一点：默认 max 只比旁白多 1.5s，看不出可呼吸空间
    say(f"\n下一步：填 {pj.parent / 'plan.json'} 里每段的 at（这段内容在原录屏第几秒）"
        f"，以及 shots（推镜点）")


def _all_at_filled(plan: dict) -> bool:
    return all(s.get("at") is not None for s in plan.get("segments", []))


def cmd_cut(a) -> None:
    pj = Path(a.project).resolve()
    base = pj.parent
    plan_p = base / "plan.json"
    plan = load(plan_p)
    if not _all_at_filled(plan):
        die("plan.json 里还有段没填 at —— 先看 scan/ 的联系表把取材点填上")
    tool("screencut.py", "cut", plan_p, "-p", pj, *(["--force"] if a.force else []))
    if plan.get("shots"):
        tool("screencut.py", "zooms", plan_p, "-p", pj)


def _timeline_total(base: Path) -> float:
    tl = base / "work" / "timeline.json"
    if tl.is_file():
        try:
            return float(json.loads(tl.read_text(encoding="utf-8"))["total"])
        except Exception:  # noqa: BLE001
            pass
    return 0.0


def _music_up(base: str, timeout: float = 3.0) -> bool:
    """音乐站在不在：首页能取到就算在。"""
    if not base:
        return False
    try:
        with urllib.request.urlopen(base.rstrip("/") + "/", timeout=timeout) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def music_base(explicit: str | None = None, no_local: bool = False) -> tuple[str, bool]:
    """找一个能用的音乐站，返回 (base, 是不是这次现场拉起来的)。

    顺序：`--base` / `MUSIC_BASE` 指的地方 → 能连上就用；连不上（或压根没配）
    就调 `musicdl.py serve`：本地有 music-dl 就用，没有就从 GitHub release 下一个，
    起一个只听 127.0.0.1 的临时实例。`no_local` 时不许联网装，直接报错。
    """
    want = (explicit or os.environ.get("MUSIC_BASE") or "").strip().rstrip("/")
    if want and _music_up(want):
        return want, False
    if no_local:
        die(f"音乐站连不上：{want or '(没配 MUSIC_BASE)'}\n"
            "    a) 起一个：music-dl web --no-browser -p 8080，再设 "
            "MUSIC_BASE=http://127.0.0.1:8080/music\n"
            "    b) 用自己的曲子：bgm <project> --file 曲子.mp3")
    if want:
        say(f"[i] {want} 连不上，改用本地 music-dl 实例")
    else:
        say("[i] 没配音乐站，用本地 music-dl 实例")
    out = tool("musicdl.py", "serve", "--json", capture=True)
    info = json.loads(out.strip().splitlines()[-1])
    say(f"[i] 音乐站在跑了：{info['base']}（pid {info['pid']}）")
    return info["base"], not info.get("reused")


def cmd_bgm(a) -> None:
    """配乐来自 go-music-dl 的服务，或者你自己给的曲子；本仓库不造音乐。"""
    pj = Path(a.project).resolve()
    base = pj.parent
    proj = load(pj)
    proj.setdefault("bgm", {})
    if a.off:
        proj["bgm"].update(src="", off=True)
        save(pj, proj)
        say("[+] BGM 已关掉（成片照样有旁白/字幕/音效）")
        return
    want = _timeline_total(base) or 80.0
    (base / "assets").mkdir(parents=True, exist_ok=True)
    mp3 = base / "assets" / "bgm.mp3"

    if a.file:
        src = Path(a.file).expanduser().resolve()
        if not src.is_file():
            die(f"找不到 {src}")
        if src != mp3:
            shutil.copyfile(src, mp3)
        via = f"本地文件 {src.name}"
    else:
        want_base, booted = music_base(a.base, a.no_local)
        try:
            if a.pick:
                tool("bgm.py", "--base", want_base, "--local", "off",
                     "get", a.pick, mp3, "--source", a.source)
                via = f"音乐站 id={a.pick} [{a.source}]"
            else:
                keys = a.q or ["upbeat technology", "lofi study", "chill background"]
                out = tool("bgm.py", "--base", want_base, "--local", "off",
                           "search", *keys, "--json", capture=True)
                rows = [r for r in json.loads(out).get("rows", []) if r.get("dur", 0) >= 45]
                if not rows:
                    die("音乐站没搜到合适的：换关键词，或 --file 用自己的曲子")
                best = max(rows, key=lambda r: r.get("score", 0) + (6 if r["dur"] >= want else 0))
                m, s = divmod(best["dur"], 60)
                say(f"[i] 选中 {best['name']} — {best['artist']}  {m}:{s:02d}  "
                    f"id={best['id']} source={best.get('source') or 'netease'}")
                tool("bgm.py", "--base", want_base, "--local", "off",
                     "get", best["id"], mp3, "--source", best.get("source") or "netease")
                via = f"音乐站 {best['name'][:20]}"
        finally:
            if booted:
                subprocess.run([PY, str(ROOT / "musicdl.py"), "stop"],
                               capture_output=True, text=True)

    proj["bgm"].pop("off", None)
    proj["bgm"]["src"] = "assets/bgm.mp3"
    proj["bgm"]["volume"] = a.volume
    proj["bgm"]["duck"] = False
    save(pj, proj)
    say(f"[+] BGM ← {via}；写进 {pj.name}：assets/bgm.mp3 volume={a.volume} duck=False")


def music_inventory() -> Path:
    library = ROOT.parent / "public" / "audio" / "bgm"
    presets = sorted(p.name for p in library.glob("*.mp3"))
    binary = musicdl.find_bin()
    service = "已配置" if os.environ.get("MUSIC_BASE") else "未配置"
    say(f"[i] VideoForge 曲库 {', '.join(presets) or '无预设'}")
    say(f"[i] go-music-dl 本地程序 {binary or '未找到'}，MUSIC_BASE {service}")
    return library


def prepare_music(a, pj: Path, proj: dict) -> None:
    library = music_inventory()
    bgm = proj.setdefault("bgm", {})
    if a.bgm == "off":
        bgm.update(src="", off=True)
        save(pj, proj)
        return
    if a.bgm_file:
        cmd_bgm(argparse.Namespace(project=str(pj), file=a.bgm_file, off=False, volume=0.11))
        bgm = load(pj)["bgm"]
    elif not bgm.get("src") and not bgm.get("off"):
        # The bundled editorial track starts with ~7 s of near silence.
        preset = library / "lofi-editorial.mp3"
        if not preset.is_file():
            die("缺少本地预设，请先通过 bgm 配置授权音乐，或明确选择 --bgm off")
        dst = pj.parent / "assets" / "vf-lofi.wav"
        dst.parent.mkdir(exist_ok=True)
        if not dst.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-n", "-ss", "10.48", "-i", str(preset),
                            "-ar", "48000", "-c:a", "pcm_s16le", str(dst)], check=True)
        bgm.update(src="assets/vf-lofi.wav", volume=0.11, duck=False)
        save(pj, proj)
    try:
        say("[i] BGM " + delivery.check_music(pj.parent, bgm))
    except ValueError as exc:
        die(str(exc))


def cmd_build(a) -> None:
    pj = Path(a.project).resolve()
    base = pj.parent
    proj = load(pj)
    if not proj.get("segments"):
        die(f"{pj.name} 里 segments 是空的 —— 先写文案（rec2video.py script）")

    prepare_music(a, pj, proj)
    plan_p = base / "plan.json"
    cut_done = "screen-edit" in str(Path(proj["video"]["src"]).name)
    if plan_p.is_file() and _all_at_filled(load(plan_p)) and not cut_done:
        tool("render.py", "tts", pj, *(["--force"] if a.force else []))
        cmd_cut(argparse.Namespace(project=str(pj), force=a.force))
    elif plan_p.is_file() and not cut_done:
        say("[!] plan.json 里还有段没填 at —— 这次直接用原录屏整段渲染（stretch 对齐）")
    args = ["run", pj] + (["--force"] if a.force else [])
    if a.preview:
        args += ["--preview", str(a.preview)]
    if getattr(a, "encoder", None):
        args += ["--encoder", a.encoder]
    tool("render.py", *args)
    name = proj.get("name") or pj.stem
    out = base / "out" / (f"{name}-preview.mp4" if a.preview else f"{name}.mp4")
    if not out.is_file():
        die(f"未生成 {out}")
    if a.preview or a.render_only:
        say(f"[i] 仅渲染，尚未检查交付材料 {out}")
        return
    cmd_check(a, inventory=False, rendered=out)


def cmd_check(a, *, inventory=True, rendered: Path | None = None) -> None:
    pj = Path(a.project).resolve()
    proj = load(pj)
    name = proj.get("name") or pj.stem
    folder = pj.parent / "out" / name
    video = folder / f"{name}.mp4"
    if inventory:
        music_inventory()
    errors = []
    if not report_hook(proj, pj):
        errors.append("标题与口播首句检查未通过")
    try:
        say("[i] BGM " + delivery.check_music(pj.parent, proj.get("bgm") or {}))
    except ValueError as exc:
        errors.append(str(exc))
    try:
        reply = delivery.check_package(folder, rendered or video, proj.get("title", "").strip())
    except ValueError as exc:
        errors.append(str(exc))
    if errors:
        die(f"交付检查未通过 {folder}\n" + "\n".join(errors))
    tool("screencut.py", "check", pj)
    if rendered is not None:
        # Only replace the previous release after all checks have passed.
        shutil.copy2(rendered, video)
        subs = pj.parent / "work" / "subs.srt"
        if subs.is_file():
            shutil.copy2(subs, folder / f"{name}.srt")
    say("[✓] 文件检查通过。试听片头、核对封面与口播数字后，将以下内容直接展示给用户。")
    say(reply)


def python_for_cover() -> str | None:
    """封面靠 playwright 截 HTML。当前解释器没装就找机器上装了的那个。"""
    def ok(p: str) -> bool:
        try:
            return subprocess.run([p, "-c", "import playwright"], capture_output=True,
                                  timeout=25).returncode == 0
        except Exception:  # noqa: BLE001
            return False
    if ok(PY):
        return PY
    home = Path.home()
    for c in (os.environ.get("REC2VIDEO_PY"), home / "miniconda3" / "python.exe",
              home / "anaconda3" / "python.exe", "/usr/bin/python3"):
        if c and Path(str(c)).is_file() and ok(str(c)):
            return str(c)
    return None


def cmd_cover(a) -> None:
    pj = Path(a.project).resolve()
    base = pj.parent
    proj = load(pj)
    spec = Path(a.spec).resolve() if a.spec else base / "cover" / "spec.json"
    if not spec.is_file() and not a.spec:
        repo = a.repo or proj.get("repo") or (proj.get("cover") or {}).get("repo_url")
        if not repo:
            die("没有封面配置，请指定 --spec 或 --repo")
        tool("cover.py", "spec", "--repo", repo, "-o", spec.parent, "-s", a.sizes)
    data = load(spec)
    if data.get("title_cn") == "一句话写清它是什么" or "在这里写两行卖点" in data.get("desc", ""):
        die(f"请先将 {spec} 的占位标题和卖点改为本期文案，再运行 cover")
    py = python_for_cover()
    if not py:
        die("封面需要 playwright，请安装后重新运行 cover")
    folder = base / "out" / (proj.get("name") or pj.stem)
    tool("cover.py", "render", spec, "-o", folder, "-s", a.sizes, "--stem", "cover", py=py)
    say(f"[+] 封面在 {folder}。请核对 publish.md 后执行 check。")


# ---------------------------------------------------------------- CLI

def main() -> None:
    ap = argparse.ArgumentParser(
        prog="rec2video",
        description="一段录屏 → 一条能发布的介绍片（配音/字幕/推镜/音效/BGM/封面）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="典型流程：new --title → script（顺手验首句）→ cover → 准备 publish.md → build（含 check）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="体检环境").set_defaults(func=cmd_doctor)

    sub.add_parser("ls", help="列出 projects/ 下所有工程（时长/体积/标题）").set_defaults(func=cmd_ls)

    n = sub.add_parser("new", help="建工程（探测录屏 + 联系表 + project.json）")
    n.add_argument("src", help="录屏文件（OBS / Recordly / 系统录屏都行）")
    n.add_argument("-d", "--dir",
                   help="工程目录：给名字就放在 <skill>/<名字>；给绝对路径则原样使用")
    n.add_argument("--name", help="工程名，也是成片文件名")
    n.add_argument("--repo", help="GitHub 仓库地址（填片尾标版 + 封面）")
    n.add_argument("--title", help="发布标题原文（口播第一段照抄它，一字不改；先定标题再写文案）")
    n.add_argument("--voice", default="voice-120", help="音色 slug，默认 voice-120（大肥鱼）")
    n.add_argument("--layout", choices=["full", "studio", "classic"], default="full",
                   help="画面布局：full=1920x1080满幅极清（默认，近示例）；studio=1760x990演播室圆角投影；classic=旧1560x878")
    n.add_argument("--script", help="文案 txt（一行一段），建工程时一起灌进去")
    n.add_argument("--force", action="store_true")
    n.set_defaults(func=cmd_new)

    s = sub.add_parser("script", help="把 txt 文案灌进 project.json")
    s.add_argument("project")
    s.add_argument("txt")
    s.add_argument("--title", help="顺手把发布标题写进 project.json 的 title")
    s.set_defaults(func=cmd_script)

    hk = sub.add_parser("hook", help="查首句是不是发布标题原句")
    hk.add_argument("project")
    hk.add_argument("--title", help="临时给一个标题（不写回 project.json）")
    hk.set_defaults(func=cmd_hook)

    i = sub.add_parser("info", help="录屏参数 + 抽帧")
    i.add_argument("project")
    i.add_argument("--every", type=float, default=5.0)
    i.set_defaults(func=cmd_info)

    t = sub.add_parser("tts", help="配音 + 时间轴")
    t.add_argument("project")
    t.add_argument("--force", action="store_true")
    t.set_defaults(func=cmd_tts)

    kk = sub.add_parser("key", help="把配音 key 交给 latent-media 保存")
    kk.add_argument("token", help="lat_tk_xxx")
    kk.set_defaults(func=cmd_key)

    sb = sub.add_parser("subs", help="只重出字幕（ass + srt）")
    sb.add_argument("project")
    sb.set_defaults(func=cmd_subs)

    p = sub.add_parser("plan", help="生成 plan.json 骨架")
    p.add_argument("project")
    p.add_argument("--crop")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_plan)

    c = sub.add_parser("cut", help="按 plan.json 反剪 + 换算推镜")
    c.add_argument("project")
    c.add_argument("--force", action="store_true")
    c.set_defaults(func=cmd_cut)

    b = sub.add_parser("bgm", help="找一段 BGM 并用上")
    b.add_argument("project")
    b.add_argument("-q", "--q", nargs="+", help="音乐站搜索关键词（需 MUSIC_BASE）")
    b.add_argument("--pick", help="直接指定音乐站 id")
    b.add_argument("--source", default="netease",
                   help="配合 --pick：曲子的来源（search 结果里的 source 字段）")
    b.add_argument("--base", help="音乐站地址，默认取 MUSIC_BASE")
    b.add_argument("--no-local", action="store_true",
                   help="音乐站连不上时不要现场拉 music-dl（默认会去 GitHub release 下）")
    b.add_argument("--file", help="用本地曲子（最省事）")
    b.add_argument("--off", action="store_true", help="关掉 BGM")
    b.add_argument("--volume", type=float, default=0.12)
    b.set_defaults(func=cmd_bgm)

    d = sub.add_parser("build", help="配音 → 反剪 → 配乐 → 渲染")
    d.add_argument("project")
    d.add_argument("--render-only", action="store_true", help="只生成中间视频，交付前仍须 check")
    d.add_argument("--preview", type=float, help="只渲前 N 秒")
    d.add_argument("--force", action="store_true", help="重做配音/重切")
    d.add_argument("--bgm", choices=["auto", "off"], default="auto",
                   help="auto=沿用工程配置，未指定时使用本地预设；off=明确关闭配乐")
    d.add_argument("--bgm-file", help="用自己的曲子（复制进 assets/bgm.mp3）")
    d.add_argument("--encoder", choices=["auto", "nvenc", "qsv", "cpu"], default="auto",
                   help="编码器：auto 自动优选 GPU NVENC/QSV 极速导出，回退 libx264")
    d.add_argument("--no-local", action="store_true",
                   help="兼容旧命令。build 默认只检查本机曲库和工具配置")
    d.set_defaults(func=cmd_build)

    k = sub.add_parser("check", help="交付前自检")
    k.add_argument("project")
    k.set_defaults(func=cmd_check)

    v = sub.add_parser("cover", help="出四种比例的封面")
    v.add_argument("project")
    v.add_argument("--repo")
    v.add_argument("--spec", help="已有封面配置，默认使用工程 cover/spec.json")
    v.add_argument("--sizes", default=",".join(delivery.RATIOS))
    v.set_defaults(func=cmd_cover)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
