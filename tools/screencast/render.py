#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rec2video · render — 把「口播文案 + 画面 + BGM」合成成片。

一条命令把文案、配音、字幕、点击推镜、点击音效、恒定低音量 BGM 混音（默认关闭人声闪避）全部做完。

    python scripts/render.py init  myvideo            # 生成 project.json 骨架
    python scripts/render.py probe myvideo/project.json
    python scripts/render.py run   myvideo/project.json

一般不用直接调它，走上层 `rec2video.py build` 即可。
零 Python 依赖，只要求 PATH 里有 ffmpeg / ffprobe。TTS 走 Latent Audio
（Latent Audio 的 /v1/audio/speech 接口，key 自己填；也可用现成音频文件，
或复用上一次的 narration.wav）。

设计参照 Recordly 的演示节奏：画面嵌在深色画框里，点击处做一次
「ease-out 推近 → 停留 → ease-in 拉回」的推镜，同时打一记合成点击音效；
转场和花哨贴纸一概不要。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave
import zlib
from pathlib import Path

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
ROOT = Path(__file__).resolve().parent.parent      # tools/ 目录
REPO_ROOT = ROOT.parent                            # VideoForge 仓库根（public/sfx 在这层）
SFX_LIBRARY_NAMES = (
    "whoosh", "pop", "ding", "sparkle", "tick",
    "stamp", "thud", "mallet", "click", "chime",
)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/141.0 Safari/537.36"
SR = 48000


# ════════════════════════════════════════════════════════════ 基础工具
def sh(cmd, cwd=None, check=True, binary=False):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=not binary)
    if check and res.returncode != 0:
        err = res.stderr if isinstance(res.stderr, str) else (res.stderr or b"").decode("utf-8", "replace")
        raise SystemExit(f"[!] 命令失败：{' '.join(map(str, cmd))[:200]}\n{err[-2500:]}")
    return res


def media_info(path: Path) -> dict:
    res = sh([FFPROBE, "-v", "error", "-print_format", "json",
              "-show_format", "-show_streams", str(path)])
    d = json.loads(res.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    f = d.get("format", {})
    return {
        "duration": float(f.get("duration") or 0),
        "w": int(v["width"]) if v else 0,
        "h": int(v["height"]) if v else 0,
        "fps": eval_fps(v.get("r_frame_rate", "0/1")) if v else 0.0,
        "size": int(f.get("size") or 0),
        "vcodec": v.get("codec_name", "") if v else "",
    }


def eval_fps(r: str) -> float:
    try:
        a, b = r.split("/")
        return round(float(a) / float(b), 3) if float(b) else 0.0
    except Exception:
        return 0.0


def decode_pcm(path: Path) -> bytes:
    res = sh([FFMPEG, "-v", "error", "-i", str(path), "-ar", str(SR), "-ac", "2",
              "-f", "s16le", "-"], binary=True)
    return res.stdout


def latent_cli() -> str:
    """优先调用 VideoForge 内置 tools/latent_media.py，兼容外部 LATENT_CLI。"""
    home = Path.home()
    for c in (os.environ.get("LATENT_CLI"),
              str(Path(__file__).resolve().parents[1] / "latent_media.py"),
              str(home / ".workbuddy" / "skills" / "latent-media" / "scripts" / "latent.py"),
              shutil.which("latent.py"), shutil.which("latent")):
        if c and Path(str(c)).is_file():
            return str(c)
    raise SystemExit(
        "[!] 找不到 latent-media 的 CLI（配音靠它做，本仓库不内置 TTS）。\n"
        "    装：git clone https://github.com/guohuiyuan/latent-media ~/.workbuddy/skills/latent-media\n"
        "    或设 LATENT_CLI=/path/to/latent.py")


def tts_sig(segs: list[dict], voice: str) -> str:
    """配音缓存的指纹：文案文本 + 音色。文案一改就必须重配，否则声画错位。"""
    h = hashlib.sha1()
    h.update(voice.encode("utf-8"))
    for s in segs:
        h.update(b"\x00")
        h.update(str(s.get("tts", "")).encode("utf-8"))
    return h.hexdigest()


def tts_batch(pr: "Project", voice: str, segs: list[dict], force: bool) -> None:
    """一段一句，交给 latent.py 批量合成（--text-file + --split-lines）。"""
    files = [pr.vo / f"seg{i:02d}.mp3" for i in range(1, len(segs) + 1)]
    sig_p = pr.vo / "manifest.json"
    sig = tts_sig(segs, voice)
    prev = {}
    if sig_p.is_file():
        try:
            prev = json.loads(sig_p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            prev = {}
    stale = prev.get("sig") != sig
    if not force and not stale and all(f.is_file() for f in files):
        print(f"[=] 复用 {len(files)} 段配音（文案没变；--force 可重做）")
        return
    if stale and not force and any(f.is_file() for f in files):
        print("[i] 文案或音色变了 → 重新配音（旧音频会被覆盖）")
    cli = latent_cli()
    txt = pr.work / "tts-input.txt"
    txt.write_text("\n".join(s["tts"] for s in segs), encoding="utf-8")
    for old in pr.vo.glob("seg-*.mp3"):          # 清掉上次中断留下的半成品
        old.unlink()
    print(f"[>] 配音 {len(segs)} 段 ← latent-media ({Path(cli).name}, voice={voice})")
    cmd = [sys.executable, cli, "tts", "--voice", voice, "--text-file", str(txt),
           "--split-lines", "-o", str(pr.vo) + os.sep, "--name", "seg", "--json"]
    res = sh(cmd, check=False)
    if res.returncode != 0:
        raise SystemExit(f"[!] latent.py tts 失败\n{(res.stderr or res.stdout or '')[-1500:]}")
    produced = sorted(pr.vo.glob("seg-*.mp3"))
    if len(produced) != len(segs):
        raise SystemExit(f"[!] 期望 {len(segs)} 段，实际拿到 {len(produced)} 段：{pr.vo}")
    for src, dst in zip(produced, files):        # seg-01.mp3 → seg01.mp3
        src.replace(dst)
    for extra in pr.vo.glob("seg[0-9][0-9].mp3"):  # 段数变少时清掉多出来的
        if extra not in files:
            extra.unlink()
    sig_p.write_text(json.dumps({"sig": sig, "voice": voice, "segments": len(segs)},
                                ensure_ascii=False), encoding="utf-8")


# ════════════════════════════════════════════════════════════ 工程目录
class Project:
    def __init__(self, path: Path):
        self.path = Path(path).resolve()
        self.root = self.path.parent
        self.d = json.loads(self.path.read_text(encoding="utf-8"))
        self.vo = self.root / "vo"
        self.work = self.root / "work"
        self.out = self.root / "out"
        for p in (self.vo, self.work, self.out):
            p.mkdir(parents=True, exist_ok=True)

    def rel(self, k: str) -> Path:
        p = Path(k)
        return p if p.is_absolute() else self.root / p

    def get(self, *keys, default=None):
        cur = self.d
        for k in keys:
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return cur

    # 常用派生值
    @property
    def segments(self) -> list[dict]:
        return self.d.get("segments", [])

    @property
    def timeline(self) -> dict | None:
        p = self.work / "timeline.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    @property
    def narration(self) -> Path:
        return self.work / "narration.wav"

    @property
    def ass(self) -> Path:
        return self.work / "subs.ass"

    @property
    def total(self) -> float:
        tl = self.timeline
        return tl["total"] if tl else 0.0


# ════════════════════════════════════════════════════════════ 1. 配音（交给 latent-media）
def stage_tts(pr: Project, force: bool = False) -> dict:
    prov = pr.get("voice", "provider", default="latent")
    gap = float(pr.get("voice", "gap", default=0.32))
    segs = pr.segments
    if not segs:
        raise SystemExit("[!] project.json 里 segments 是空的")

    if prov == "existing":
        if not pr.narration.is_file():
            raise SystemExit(f"[!] provider=existing 但 {pr.narration} 不存在")
        print(f"[=] 复用现成旁白 {pr.narration.name}，total={pr.total:.2f}s")
        return pr.timeline or {}

    voice = pr.get("voice", "voice", default="voice-120")
    if prov == "latent":
        tts_batch(pr, voice, segs, force)

    pcm = bytearray()
    silence = b"\x00" * int(SR * gap) * 4
    timeline, t = [], 0.0
    for i, seg in enumerate(segs, start=1):
        sub = seg.get("sub") or re.sub(r"\[[^\]]+\]", "", seg.get("tts", ""))
        if prov == "files":
            src = pr.rel(seg.get("audio", ""))
            if not src.is_file():
                raise SystemExit(f"[!] 第 {i} 段音频不存在: {src}")
            mp3 = src
        else:
            mp3 = pr.vo / f"seg{i:02d}.mp3"
            if not mp3.is_file():
                raise SystemExit(f"[!] 第 {i} 段配音缺失：{mp3}")
        dur = media_info(mp3)["duration"]
        timeline.append({"i": i, "start": round(t, 3), "dur": round(dur, 3),
                         "end": round(t + dur, 3), "sub": sub, "file": str(mp3)})
        pcm += decode_pcm(mp3)
        t += dur
        if i < len(segs):            # 段间留白，最后一段不留
            pcm += silence
            t += gap

    total = len(pcm) / (SR * 4)
    with wave.open(str(pr.narration), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(pcm))
    plan = {"total": round(total, 3), "gap": gap, "voice": voice, "segs": timeline}
    (pr.work / "timeline.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print(f"[+] 旁白 {total:.2f}s / {len(segs)} 段 → {pr.narration.name}")
    for s in timeline:
        print(f"    {s['start']:6.2f}-{s['end']:6.2f}  {s['sub'][:34]}")
    return plan


# ════════════════════════════════════════════════════════════ 2. 字幕
def ass_time(t: float) -> str:
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def srt_time(t: float) -> str:
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}"


STRONG = "，。：；？！"          # 语义停顿，优先在这断
WEAK = "、"                      # 枚举顿号，万不得已才断（否则会把 txt、epub、html 拆开）


def wrap(text: str, limit: int = 20) -> str:
    """超长一行折两行：只断在标点后，避免 libass 在词中间硬断。"""
    if len(text) <= limit + 4:
        return text
    mid = len(text) / 2
    for charset in (STRONG, WEAK):
        cuts = [i for i, ch in enumerate(text) if ch in charset and 0 < i < len(text) - 1]
        if cuts:
            best = min(cuts, key=lambda i: abs(i - mid))
            return text[:best + 1] + r"\N" + text[best + 1:]
    return text


def stage_subs(pr: Project) -> Path:
    plan = pr.timeline
    if not plan:
        raise SystemExit("[!] 还没有 timeline.json，先跑 tts")
    total = plan["total"]
    segs = plan["segs"]
    sc = pr.get("subtitle", default={}) or {}
    font = sc.get("font", "Microsoft YaHei")
    size = sc.get("size", 52)
    mv = sc.get("margin_v", 54)
    wrap_limit = int(sc.get("wrap", 16))

    cap = pr.get("caption", default={}) or {}
    c_in = float(cap.get("start_at", 0.30))
    c_out = float(cap.get("start_until", 4.40))
    e_in = float(cap.get("end_at", max(total - 6.4, 0)))

    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {pr.get('output', 'w', default=1920)}
PlayResY: {pr.get('output', 'h', default=1080)}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00121212,&H64000000,-1,0,0,0,100,100,1,0,1,3.6,1.6,2,120,120,{mv},1
Style: Bar,{font},{max(int(size * 0.82), 24)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,0,0,8,40,40,14,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    caps = []
    if cap.get("start"):
        caps.append(f"Dialogue: 1,{ass_time(c_in)},{ass_time(c_out)},Bar,,0,0,0,,{cap['start']}")
    if cap.get("end"):
        caps.append(f"Dialogue: 1,{ass_time(e_in)},{ass_time(total)},Bar,,0,0,0,,{cap['end']}")
    ass += "\n".join(caps) + ("\n" if caps else "")
    for s in segs:
        end = min(s["start"] + s["dur"] + 0.30, total)
        ass += f"Dialogue: 0,{ass_time(s['start'])},{ass_time(end)},Sub,,0,0,0,,{wrap(s['sub'], wrap_limit)}\n"
    pr.ass.write_text(ass, encoding="utf-8")

    srt = []
    for i, s in enumerate(segs, start=1):
        end = min(s["start"] + s["dur"] + 0.30, total)
        srt.append(f"{i}\n{srt_time(s['start'])} --> {srt_time(end)}\n{s['sub']}\n")
    (pr.work / "subs.srt").write_text("\n".join(srt), encoding="utf-8")
    print(f"[+] 字幕 {pr.ass.name} + subs.srt（{len(segs)} 条）")
    return pr.ass


# ════════════════════════════════════════════════════════════ 3. 素材：遮罩 + 点击音
def write_png(path: Path, w: int, h: int, rows: list[bytes]) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + r for r in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 6))
                     + chunk(b"IEND", b""))


def make_mask(path: Path, w: int, h: int, radius: int) -> None:
    """圆角矩形蒙版：圆内纯白、圆外纯黑。
    alphamerge 取的是灰度通道而不是 alpha，所以只能这么做。"""
    cx, cy = w / 2, h / 2
    hw, hh = cx - radius, cy - radius
    rows = []
    for y in range(h):
        dy = max(0.0, abs(y + 0.5 - cy) - hh)
        row = bytearray()
        for x in range(w):
            dx = max(0.0, abs(x + 0.5 - cx) - hw)
            d = math.hypot(dx, dy)
            v = int(min(1.0, max(0.0, radius - d + 0.5)) * 255)
            row += bytes((v, v, v, 255))
        rows.append(bytes(row))
    write_png(path, w, h, rows)


def one_click(seed: int, pitch: float = 1.0) -> list[float]:
    """合成一记 UI 点击：噪声瞬态 + 两个短音调 + 低频实体感。"""
    import random
    rs = random.Random(seed)
    n = int(0.060 * SR)
    out = []
    noise_prev = 0.0
    for i in range(n):
        t = i / SR
        nz = rs.gauss(0, 1)
        hp = nz - noise_prev          # 一阶差分 = 高通，做出"咔"的锐利起音
        noise_prev = nz
        body = hp * math.exp(-t / 0.0040) * 0.80
        tone = (math.sin(2 * math.pi * 2100 * pitch * t) * math.exp(-t / 0.0085) * 0.42
                + math.sin(2 * math.pi * 1080 * pitch * t) * math.exp(-t / 0.013) * 0.24)
        thump = math.sin(2 * math.pi * 155 * t) * math.exp(-t / 0.026) * 0.30
        out.append(body + tone + thump)
    peak = max(abs(v) for v in out) or 1.0
    out = [v / peak * 0.36 for v in out]
    k = int(0.001 * SR)               # 首尾 1ms 斜坡，避免爆音
    for i in range(k):
        out[i] *= i / k
        out[-1 - i] *= i / k
    return out


def _resolve_sfx_wav(name: str, pr: "Project | None" = None) -> Path | None:
    """按优先级寻找标准短音效 WAV：工程内 sfx/ → VideoForge public/sfx/。"""
    key = Path(name).stem.lower()
    candidates: list[Path] = []
    if pr is not None:
        candidates.append(pr.root / "sfx" / f"{key}.wav")
        p_direct = Path(name)
        if p_direct.is_file():
            return p_direct
    candidates.append(REPO_ROOT / "public" / "sfx" / f"{key}.wav")
    for c in candidates:
        if c.is_file():
            return c
    return None


def _load_sfx_mono(name: str, pr: "Project | None" = None, seed: int = 17) -> list[float]:
    """将标准 SFX WAV 解码重采样为 48kHz 浮点单声道数组；缺失 click 时回退合成。"""
    wav_p = _resolve_sfx_wav(name, pr)
    if wav_p is not None:
        pcm = decode_pcm(wav_p)
        if pcm:
            n_frames = len(pcm) // 4
            # decode_pcm 输出 48kHz stereo s16le，取左声道并将单声峰值归一至 0.90，确保 10 声存在感一致
            samples = struct.unpack(f"<{n_frames * 2}h", pcm)
            mono = [samples[i * 2] / 32768.0 for i in range(n_frames)]
            peak = max((abs(x) for x in mono), default=0.0)
            if peak > 1e-4:
                scale = 0.90 / peak
                return [x * scale for x in mono]
            return mono
    if Path(name).stem.lower() == "click":
        return one_click(seed)
    return []


def collect_sfx_cues(pr: "Project", total: float) -> list[dict]:
    """汇总手动 sfx.cues 与自动节奏音效（开场 pop / 大切镜 whoosh / 点击 click / 揭晓 sparkle / 收官 chime），
    并执行与 Remotion SfxTrack 一致的防撞车规则（min_gap 默认 0.35s + 同类连播 x0.65 降音）。"""
    cfg = pr.get("sfx", default={}) or {}
    if cfg.get("enabled", True) is False:
        return []
    auto = bool(cfg.get("auto", True))
    min_gap = float(cfg.get("min_gap", 0.35))
    repeat_scale = float(cfg.get("repeat_scale", 0.65))

    tl = pr.timeline or {}
    segs = tl.get("segs") or []
    seg_starts = {int(s["i"]): float(s["start"]) for s in segs}

    raw: list[dict] = []

    # 1) 手动精编 cues（最高优先级，支持 at 秒数或 seg + off 段落锚点）
    for c in (cfg.get("cues") or []):
        sfx_name = str(c.get("sfx") or "ding").strip()
        if "at" in c and c["at"] is not None:
            t = float(c["at"])
        elif "seg" in c and int(c["seg"]) in seg_starts:
            t = seg_starts[int(c["seg"])] + float(c.get("off", 0.0))
        else:
            continue
        if 0.0 <= t < total:
            raw.append({
                "at": round(t, 3),
                "sfx": sfx_name,
                "vol": float(c.get("vol", 0.85)),
                "priority": 0,
                "note": str(c.get("note", "manual")),
            })

    # 2) 自动节奏音效（补足录屏片子的听觉反馈，且克制不轰炸）
    if auto and total > 1.0:
        # 2a) 开场首句轻脆弹出
        raw.append({"at": 0.06, "sfx": "pop", "vol": 0.68, "priority": 1, "note": "auto:opening"})

        # 2b) 依据 plan.json 识别「原片非连续跳剪」（跨场景切镜，提前 0.14s 对齐切点）
        plan_p = pr.root / "plan.json"
        plan_segs = []
        if plan_p.is_file():
            try:
                plan_segs = json.loads(plan_p.read_text(encoding="utf-8")).get("segments") or []
            except (OSError, ValueError):
                plan_segs = []

        last_seg_idx = len(segs)
        if len(plan_segs) == len(segs) and len(segs) >= 2:
            gap = float(tl.get("gap", pr.get("voice", "gap", default=0.24)))
            for idx in range(1, len(segs)):
                prev_at = plan_segs[idx - 1].get("at")
                cur_at = plan_segs[idx].get("at")
                if prev_at is None or cur_at is None:
                    continue
                prev_want = float(segs[idx - 1]["dur"]) + gap
                jump = abs(float(cur_at) - (float(prev_at) + prev_want))
                if jump >= 2.0:
                    cut_t = float(segs[idx]["start"])
                    is_final_reveal = (idx == last_seg_idx - 1)
                    if is_final_reveal:
                        raw.append({"at": round(max(0.0, cut_t + 0.08), 3), "sfx": "sparkle",
                                    "vol": 0.72, "priority": 1, "note": f"auto:reveal@seg{idx + 1}"})
                    else:
                        raw.append({"at": round(max(0.0, cut_t - 0.14), 3), "sfx": "whoosh",
                                    "vol": 0.56, "priority": 2, "note": f"auto:cut@seg{idx + 1}"})

        # 2c) 推镜与点击聚焦（ring=true 打清脆 click，纯文字放大打轻柔 whoosh）
        for z in (pr.d.get("zooms") or []):
            zt = float(z["at"])
            if z.get("ring", True):
                raw.append({"at": round(zt, 3), "sfx": "click", "vol": 0.88,
                            "priority": 1, "note": "auto:zoom-click"})
            else:
                raw.append({"at": round(max(0.0, zt - 0.12), 3), "sfx": "whoosh", "vol": 0.46,
                            "priority": 2, "note": "auto:zoom-whoosh"})

        # 2d) 片尾柔和收官和弦（仅片长 >= 8s 时启用）
        if total >= 8.0:
            raw.append({"at": round(max(0.0, total - 1.05), 3), "sfx": "chime", "vol": 0.46,
                        "priority": 2, "note": "auto:outro"})

    # 3) 防撞车排程：先保留全部高优先级（手动 > 核心自动 > 辅助自动），按时间合并并执行 min_gap & repeat_scale
    raw.sort(key=lambda x: (x["priority"], x["at"]))
    accepted: list[dict] = []
    for c in raw:
        if any(abs(c["at"] - a["at"]) < min_gap for a in accepted):
            if c["priority"] > 0:
                continue
        accepted.append(dict(c))

    accepted.sort(key=lambda x: x["at"])
    prev_sfx = ""
    for c in accepted:
        if c["sfx"] == prev_sfx:
            c["vol"] = round(c["vol"] * repeat_scale, 3)
        prev_sfx = c["sfx"]
    return accepted


def make_sfx_track(path: Path, cues: list[dict], dur: float, gain: float = 0.72,
                   pr: "Project | None" = None) -> int:
    """将排程好的音效列表混写成 48kHz 立体声 WAV，使用软限幅防止爆音。"""
    if not cues or dur <= 0:
        return 0
    total = int(dur * SR) + SR
    buf = [0.0] * total
    cache: dict[str, list[float]] = {}
    placed = 0
    for i, c in enumerate(cues):
        name = str(c["sfx"]).lower()
        if name not in cache:
            cache[name] = _load_sfx_mono(name, pr, seed=17 + i * 13)
        wave_data = cache[name]
        if not wave_data:
            continue
        vol = float(c.get("vol", 0.8)) * gain
        s = max(0, int(float(c["at"]) * SR))
        for j, v in enumerate(wave_data):
            if s + j < total:
                buf[s + j] += v * vol
        placed += 1
    if placed == 0:
        return 0
    # 软限幅 tanh 保护，确保清脆响亮且永不削波爆音
    pcm = b"".join(
        struct.pack("<h", max(-32768, min(32767, int(math.tanh(v) * 32767)))) * 2
        for v in buf
    )
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm)
    return placed


def make_sfx(path: Path, clicks: list[float], dur: float, gain: float = 0.55) -> None:
    """向后兼容旧接口：将纯点击时刻转为 click 音效轨。"""
    cues = [{"at": t0, "sfx": "click", "vol": 0.9} for t0 in clicks]
    make_sfx_track(path, cues, dur, gain=gain)


def detect_encoder(preferred: str = "auto", crf: int = 17) -> tuple[str, list[str]]:
    """探测本机可用 GPU 硬编（NVENC -> QSV -> libx264），兼顾极速导出与文字锐度。"""
    pref = (preferred or "auto").lower()
    order = (
        ["h264_nvenc", "h264_qsv", "libx264"]
        if pref == "auto"
        else {"nvenc": ["h264_nvenc", "libx264"], "qsv": ["h264_qsv", "libx264"], "cpu": ["libx264"]}.get(pref, ["libx264"])
    )
    for enc in order:
        if enc == "libx264":
            return enc, ["-c:v", "libx264", "-preset", "fast", "-crf", str(crf), "-pix_fmt", "yuv420p"]
        p = subprocess.run(
            [FFMPEG, "-hide_banner", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=640x360:d=0.1", "-c:v", enc, "-f", "null", "-"],
            capture_output=True,
        )
        if p.returncode == 0:
            if enc == "h264_nvenc":
                return enc, [
                    "-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq",
                    "-rc", "vbr", "-cq", str(crf), "-b:v", "10M", "-maxrate", "16M", "-pix_fmt", "yuv420p",
                ]
            if enc == "h264_qsv":
                return enc, ["-c:v", "h264_qsv", "-global_quality", str(crf), "-pix_fmt", "yuv420p"]
    return "libx264", ["-c:v", "libx264", "-preset", "fast", "-crf", str(crf), "-pix_fmt", "yuv420p"]


def resolve_layout(pr: "Project", W: int, H: int) -> tuple[str, int, int, int, int, int]:
    """解析录屏布局模式：full（1920x1080满幅直出）/ studio（1760x990预烘焙演播室）/ classic（1560x878）。"""
    vid = pr.get("video", default={}) or {}
    fr = vid.get("frame", {}) or {}
    layout = str(vid.get("layout", fr.get("layout", "full"))).lower()
    if layout == "full":
        return "full", W, H, 0, 0, 0
    if layout == "studio":
        vw = int(fr.get("w", 1760))
        vh = int(fr.get("h", 990))
        mx = int(fr.get("x", (W - vw) // 2))
        my = int(fr.get("y", (H - vh) // 2))
        radius = int(fr.get("radius", 18))
        return "studio", vw, vh, mx, my, radius
    vw = int(fr.get("w", 1560))
    vh = int(fr.get("h", 878))
    mx = int(fr.get("x", (W - vw) // 2))
    my = int(fr.get("y", 56))
    radius = int(fr.get("radius", 20))
    return "classic", vw, vh, mx, my, radius


def make_studio_backdrop(path: Path, W: int, H: int, vw: int, vh: int, mx: int, my: int,
                         mask: Path, bg0: str, bg1: str) -> None:
    """一次性预烘焙 1 帧静态渐变背景 + 柔和投影 PNG，彻底消灭每帧 CPU gblur！"""
    fc = (
        f"gradients=s={W}x{H}:c0=0x{bg0}:c1=0x{bg1}:x0=0:y0=0:x1={W}:y1={H}:d=0.1:r=1,format=rgba[bg];"
        f"[0:v]format=rgba,colorchannelmixer=rr=0:gg=0:bb=0:aa=0.58,pad={W}:{H}:{mx + 6}:{my + 16}:0x00000000,"
        f"gblur=sigma=24[sh];"
        f"[bg][sh]overlay=0:0,format=rgb24[out]"
    )
    sh([FFMPEG, "-hide_banner", "-y", "-i", str(mask), "-filter_complex", fc,
        "-map", "[out]", "-frames:v", "1", str(path)])


def make_focus_ring(path: Path, size: int = 128) -> None:
    """生成透明底亮青色聚焦光圈 PNG（用于点击/操作推镜提示，操作更清晰）。"""
    cx = cy = size / 2.0
    r_outer = size * 0.44
    r_inner = size * 0.34
    r_dot = size * 0.10
    rows = []
    for y in range(size):
        row = bytearray()
        for x in range(size):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            # Outer crisp ring + soft halo + center dot
            ring_a = max(0.0, min(1.0, (r_outer - abs(d - (r_outer + r_inner) / 2) * 2.0) * 0.16))
            if r_inner <= d <= r_outer:
                ring_a = 0.92
            elif d <= r_dot:
                ring_a = 0.88
            else:
                halo = math.exp(-((d - r_outer) ** 2) / 90.0) * 0.42
                ring_a = halo
            a = int(max(0.0, min(1.0, ring_a)) * 255)
            # Crisp electric sky-cyan (#38BDF8)
            row += bytes((56, 189, 248, a))
        rows.append(bytes(row))
    write_png(path, size, size, rows)


def stage_assets(pr: Project) -> dict:
    out_cfg = pr.get("output", default={}) or {}
    W, H = int(out_cfg.get("w", 1920)), int(out_cfg.get("h", 1080))
    layout, vw, vh, mx, my, radius = resolve_layout(pr, W, H)
    fr = pr.get("video", "frame", default={}) or {}
    bg0 = (fr.get("bg") or ["0f172a", "1e293b"])[0]
    bg1 = (fr.get("bg") or ["0f172a", "1e293b"])[1]

    mask = None
    backdrop = None
    if layout != "full":
        mask = pr.work / "mask.png"
        make_mask(mask, vw, vh, radius)
        backdrop = pr.work / "backdrop.png"
        make_studio_backdrop(backdrop, W, H, vw, vh, mx, my, mask, bg0, bg1)

    ring = pr.work / "focus_ring.png"
    make_focus_ring(ring, 128)

    sfx = None
    sfx_cues = collect_sfx_cues(pr, pr.total) if pr.total else []
    sfx_summary = "已关闭"
    if sfx_cues and pr.total:
        sfx_path = pr.work / "sfx.wav"
        gain = float(pr.get("sfx", "gain", default=0.72))
        placed = make_sfx_track(sfx_path, sfx_cues, pr.total, gain=gain, pr=pr)
        if placed:
            sfx = sfx_path
            counts: dict[str, int] = {}
            for c in sfx_cues:
                counts[c["sfx"]] = counts.get(c["sfx"], 0) + 1
            detail = ", ".join(f"{k}×{v}" for k, v in counts.items())
            sfx_summary = f"{placed} 声 ({detail})"
            (pr.work / "sfx-cues.json").write_text(
                json.dumps(sfx_cues, ensure_ascii=False, indent=2), encoding="utf-8"
            )
    print(f"[+] 布局={layout} ({vw}x{vh}, r={radius})；聚焦光圈就绪；音效 {sfx_summary}")
    return {"mask": mask, "backdrop": backdrop, "ring": ring, "sfx": sfx}


# ════════════════════════════════════════════════════════════ 4. 合成
def stage_render(pr: Project, preview: float | None = None, bgm: Path | None = None,
                 encoder: str | None = None) -> Path:
    plan = pr.timeline
    if not plan:
        raise SystemExit("[!] 还没有 timeline.json，先跑 tts")
    full_total = float(plan["total"])
    total = min(full_total, preview) if preview else full_total

    out_cfg = pr.get("output", default={}) or {}
    W = int(out_cfg.get("w", 1920))
    H = int(out_cfg.get("h", 1080))
    FPS = int(out_cfg.get("fps", 30))
    CRF = int(out_cfg.get("crf", 17))
    SAMP = float(out_cfg.get("supersample", 1.5))
    SHARPEN = bool(out_cfg.get("sharpen", True))
    enc_pref = encoder or str(out_cfg.get("encoder", "auto"))

    vid = pr.get("video", default={}) or {}
    src = pr.rel(vid["src"])
    if not src.is_file():
        raise SystemExit(f"[!] 录屏不存在: {src}")
    info = media_info(src)
    trim = float(vid.get("trim_head", 0))
    crop = vid.get("crop", "")
    layout, VW, VH, MX, MY, _radius = resolve_layout(pr, W, H)

    # 画面拉伸对齐旁白：录屏有效长度 vs 旁白总长
    stretch = 1.0
    if vid.get("stretch_to_voice", True):
        eff = max(info["duration"] - trim, 0.1)
        stretch = full_total / eff
        if abs(stretch - 1) > 0.35:
            print(f"[!] 拉伸系数 {stretch:.3f} 偏离 1 太多（录屏 {eff:.1f}s vs 旁白 {total:.1f}s），"
                  f"建议用 plan + cut 精剪；仍按此系数渲染")
    tail = f"（预览只出前 {total:.1f}s）" if preview else ""
    print(f"[i] 源 {info['w']}x{info['h']} {info['duration']:.2f}s → 旁白 {full_total:.2f}s "
          f"(stretch {stretch:.4f}, layout={layout} {VW}x{VH}){tail}")

    IW = int(round(VW * SAMP / 2) * 2)
    IH = int(round(VH * SAMP / 2) * 2)
    fr = vid.get("frame", {}) or {}
    ramp_in = float(vid.get("ramp_in", fr.get("ramp_in", 0.38)))
    hold = float(vid.get("hold", fr.get("hold", 1.25)))
    ramp_out = float(vid.get("ramp_out", fr.get("ramp_out", 0.48)))
    zooms = pr.d.get("zooms", []) or []
    cards = pr.d.get("cards", []) or []

    # ---- 输入序列
    inputs: list[list[str]] = [["-ss", f"{trim}", "-i", str(src)]]
    inputs.append(["-i", str(pr.narration)])

    bgm_path = bgm
    if bgm_path is None and pr.get("bgm", "src"):
        bgm_path = pr.rel(pr.get("bgm", "src"))
        if not bgm_path.is_file():
            bgm_path = None
    if bgm_path:
        inputs.append(["-stream_loop", "-1", "-i", str(bgm_path)])
    bgm_idx = len(inputs) - 1 if bgm_path else None

    assets = stage_assets(pr)
    mask_idx = None
    bg_idx = None
    if layout != "full":
        inputs.append(["-loop", "1", "-framerate", str(FPS), "-i", str(assets["mask"])])
        mask_idx = len(inputs) - 1
        inputs.append(["-loop", "1", "-framerate", str(FPS), "-i", str(assets["backdrop"])])
        bg_idx = len(inputs) - 1

    ring_zooms = [z for z in zooms if z.get("ring", True)]
    ring_idx = None
    if ring_zooms and assets.get("ring"):
        inputs.append(["-loop", "1", "-framerate", str(FPS), "-i", str(assets["ring"])])
        ring_idx = len(inputs) - 1

    card_idx = []
    for c in cards:
        p = pr.rel(c["png"])
        inputs.append(["-loop", "1", "-framerate", str(FPS), "-i", str(p)])
        card_idx.append(len(inputs) - 1)

    sfx_idx = None
    if assets.get("sfx") and Path(assets["sfx"]).is_file():
        inputs.append(["-i", str(assets["sfx"])])
        sfx_idx = len(inputs) - 1

    # ---- 推镜表达式（zoompan 内部用 on/FPS 当时间，支持单点自定义 hold/z）
    def T() -> str:
        return f"(on/{FPS})"

    def pulse(t0: float, z: float, z_hold: float) -> str:
        t_out = t0 + ramp_in + z_hold
        tin = f"(1-pow(1-clip(({T()}-{t0:.3f})/{ramp_in:.3f},0,1),3))"
        tout = f"(1-pow(clip(({T()}-{t_out:.3f})/{ramp_out:.3f},0,1),3))"
        return f"(1+{z - 1:.3f}*{tin}*{tout})"

    def zoom_expr() -> str:
        e = "1"
        for z in zooms:
            e = f"max({e},{pulse(float(z['at']), float(z.get('z', 1.50)), float(z.get('hold', hold)))})"
        return e

    def anchor(axis: str) -> str:
        if not zooms:
            return str(IW // 2 if axis == "x" else IH // 2)
        starts = [float(z["at"]) - ramp_in - 0.12 for z in zooms]
        e = f"{float(zooms[0].get(axis, VW // 2 if axis == 'x' else VH // 2)) * SAMP:.0f}"
        for i in range(1, len(zooms)):
            e = f"if(gte({T()},{starts[i]:.2f}),{float(zooms[i].get(axis, 0)) * SAMP:.0f},{e})"
        return e

    # ---- 滤镜图（Lanczos 超采 + 可选轻量锐化，杜绝糊字）
    f = []
    pre = f"crop={crop}," if crop else ""
    sharp_str = ",unsharp=5:5:0.42:5:5:0.0" if SHARPEN else ""
    if zooms:
        zchain = (f",zoompan=z='{zoom_expr()}'"
                  f":x='clip({anchor('x')}-{IW // 2}/zoom,0,{IW}-{IW}/zoom)'"
                  f":y='clip({anchor('y')}-{IH // 2}/zoom,0,{IH}-{IH}/zoom)'"
                  f":d=1:s={VW}x{VH}:fps={FPS}{sharp_str}")
        scale_in = f"scale={IW}:{IH}:flags=lanczos"
    else:
        zchain = f",scale={VW}:{VH}:flags=lanczos{sharp_str}"
        scale_in = ""

    pre_chain = f"{pre}{scale_in}," if scale_in else pre
    if layout == "full":
        f.append(f"[0:v]{pre_chain}fps={FPS},setpts=PTS*{stretch:.6f}"
                 f"{zchain},setpts=PTS-STARTPTS,format=yuv420p[base]")
    else:
        f.append(f"[0:v]{pre_chain}fps={FPS},setpts=PTS*{stretch:.6f}"
                 f"{zchain},setpts=PTS-STARTPTS,format=rgba[v0]")
        f.append(f"[{mask_idx}:v]format=rgba[m1]")
        f.append("[v0][m1]alphamerge[vid]")
        f.append(f"[{bg_idx}:v][vid]overlay=x={MX}:y={MY}:shortest=1,format=yuv420p[base]")

    prev = "base"

    # ---- 操作聚焦光圈（推镜到位瞬间闪现 0.55s，清晰标出点击/关注位置）
    if ring_idx is not None and ring_zooms:
        ring_half = 64
        for i, z in enumerate(ring_zooms):
            t0 = float(z["at"]) + ramp_in * 0.55
            t1 = min(total, t0 + 0.58)
            zv = float(z.get("z", 1.50))
            ax = float(z.get("x", VW / 2))
            ay = float(z.get("y", VH / 2))
            # After zoom centers on (ax, ay) clamped to [VW/(2z), VW - VW/(2z)], map target to output screen coords
            cx = max(VW / (2 * zv), min(VW - VW / (2 * zv), ax))
            cy = max(VH / (2 * zv), min(VH - VH / (2 * zv), ay))
            ox = int(round(MX + VW / 2 + (ax - cx) * zv - ring_half))
            oy = int(round(MY + VH / 2 + (ay - cy) * zv - ring_half))
            f.append(f"[{ring_idx}:v]format=rgba,fade=t=in:st={t0:.3f}:d=0.10:alpha=1,"
                     f"fade=t=out:st={max(t0, t1 - 0.22):.3f}:d=0.22:alpha=1[rg{i}]")
            f.append(f"[{prev}][rg{i}]overlay=x={ox}:y={oy}:enable='between(t,{t0:.3f},{t1:.3f})'[rgo{i}]")
            prev = f"rgo{i}"

    for i, (c, idx) in enumerate(zip(cards, card_idx)):
        t_in = float(c.get("in", 0))
        t_out = float(c.get("out", total))
        fi = float(c.get("fade_in", 0.25))
        fo = float(c.get("fade_out", 0.4))
        chain = f"[{idx}:v]format=rgba,fade=t=in:st={t_in}:d={fi}:alpha=1"
        if fo > 0:
            chain += f",fade=t=out:st={t_out - fo:.2f}:d={fo}:alpha=1"
        f.append(chain + f"[ly{i}]")
        f.append(f"[{prev}][ly{i}]overlay=x=0:y=0:enable='between(t,{t_in},{t_out})'[o{i}]")
        prev = f"o{i}"

    # 字幕每次都重生成（几十毫秒），改文案/样式即时生效，不做缓存
    stage_subs(pr)
    f.append(f"[{prev}]subtitles=filename={pr.ass.name}[vf]")

    # ---- 声音（支持 -16 LUFS 标准化）
    vo_gain = float(pr.get("voice", "gain_db", default=0))
    use_loudnorm = bool(pr.get("voice", "loudnorm", default=True))
    vo_filter = "loudnorm=I=-16:TP=-1.5:LRA=11" if use_loudnorm else f"volume={vo_gain}dB"
    if use_loudnorm and vo_gain != 0:
        vo_filter += f",volume={vo_gain}dB"
    a_parts = []
    if bgm_idx is not None:
        bvol = float(pr.get("bgm", "volume", default=0.10))
        duck = bool(pr.get("bgm", "duck", default=False))
        a_parts.append(f"[{bgm_idx}:a]aresample=48000,atrim=0:{total:.3f},asetpts=N/SR/TB,"
                       f"volume={bvol},afade=t=in:st=0:d=1.5,"
                       f"afade=t=out:st={max(total - 2.2, 0):.3f}:d=2.2[bgm]")
        if duck:
            a_parts.append(f"[1:a]{vo_filter},asplit=2[vomix][vosc]")
            a_parts.append("[bgm][vosc]sidechaincompress=threshold=0.035:ratio=6:"
                           "attack=12:release=320:makeup=1[duck]")
            mix_in = "[vomix][duck]"
        else:
            a_parts.append(f"[1:a]{vo_filter}[vomix]")
            mix_in = "[vomix][bgm]"
    else:
        a_parts.append(f"[1:a]{vo_filter}[vomix]")
        mix_in = "[vomix]"

    if sfx_idx is not None:
        a_parts.append(f"[{sfx_idx}:a]aresample=48000,atrim=0:{total:.3f},asetpts=N/SR/TB[sfx]")
        mix_in += "[sfx]"
        n_in = 3 if bgm_idx is not None else 2
    else:
        n_in = 2 if bgm_idx is not None else 1
    a_parts.append(f"{mix_in}amix=inputs={n_in}:duration=first:normalize=0,"
                   f"alimiter=limit=0.97[a]")

    fc = ";\n".join(f + a_parts)
    script = pr.work / "filtergraph.txt"
    script.write_text(fc, encoding="utf-8")

    stem = pr.d.get("name") or pr.path.stem
    out = pr.out / (f"{stem}-preview.mp4" if preview else f"{stem}.mp4")

    enc_name, enc_args = detect_encoder(enc_pref, CRF)
    cmd = [FFMPEG, "-hide_banner", "-y"]
    for grp in inputs:
        cmd += grp
    cmd += ["-filter_complex_script", str(script),
            "-map", "[vf]", "-map", "[a]", "-t", f"{total:.3f}",
            *enc_args,
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", str(out)]
    print(f"[>] 渲染 {out.name}（编码器={enc_name}, CQ/CRF={CRF}）…")
    # cwd 切到字幕目录，让 subtitles=filename= 拿到纯文件名
    sh(cmd, cwd=str(pr.work))
    mb = out.stat().st_size / 1048576
    print(f"[✓] {out}  ({mb:.1f} MB)")
    return out


# ════════════════════════════════════════════════════════════ 5. 探针 / 抽帧
def stage_probe(pr: Project, every: float = 5.0) -> None:
    src = pr.rel(pr.get("video", "src"))
    info = media_info(src)
    print(f"文件   {src}")
    print(f"时长   {info['duration']:.2f}s")
    print(f"画面   {info['w']}x{info['h']} @ {info['fps']}fps  ({info['vcodec']})")
    print(f"大小   {info['size'] / 1048576:.1f} MB")
    fr = pr.get("video", "frame", default={}) or {}
    print(f"画框   {fr.get('w', 1560)}x{fr.get('h', 878)} 基准坐标，crop="
          f"{pr.get('video', 'crop', default='(未设置，整幅缩放)')}")
    if pr.segments:
        est = sum(len(s.get("sub", "")) for s in pr.segments)
        print(f"文案   {len(pr.segments)} 段 / {est} 字（中文约 4.5 字/秒，估 "
              f"{est / 4.5:.1f}s，实际以 TTS 为准）")

    frames = pr.work / "frames"
    frames.mkdir(exist_ok=True)
    for old in frames.glob("*.jpg"):
        old.unlink()
    sh([FFMPEG, "-hide_banner", "-y", "-i", str(src), "-vf", f"fps=1/{every}",
        "-q:v", "3", str(frames / "f_%03d.jpg")])
    got = sorted(frames.glob("*.jpg"))
    print(f"[+] 抽帧 {len(got)} 张（每 {every}s）→ {frames}")
    if got:
        print("    看这些帧确定 crop 与点击时刻；帧号 i 对应 i×%g 秒" % every)


# ════════════════════════════════════════════════════════════ 6. init
SKELETON = {
    "name": "my-intro",
    "video": {
        "src": "obs-record.mkv",
        "layout": "full",
        "trim_head": 0,
        "crop": "",
        "stretch_to_voice": True,
        "ramp_in": 0.38,
        "hold": 1.25,
        "ramp_out": 0.48,
        "frame": {"w": 1760, "h": 990, "radius": 18, "bg": ["0f172a", "1e293b"]},
    },
    "voice": {"provider": "latent", "voice": "voice-120", "gap": 0.24, "gain_db": 0, "loudnorm": True},
    "segments": [
        {"tts": "[笑] GitHub 届又传来喜讯！", "sub": "GitHub 届又传来喜讯！"},
    ],
    "zooms": [{"at": 8.0, "x": 960, "y": 540, "z": 1.55, "ring": True}],
    "cards": [],
    "caption": {"start": "", "end": "", "start_at": 0.3, "start_until": 4.4},
    "subtitle": {"font": "Microsoft YaHei", "size": 52, "margin_v": 54, "wrap": 16},
    "bgm": {"src": "", "volume": 0.10, "duck": False},
    "sfx": {"enabled": True, "auto": True, "gain": 0.72, "min_gap": 0.35, "repeat_scale": 0.65, "cues": []},
    "output": {"w": 1920, "h": 1080, "fps": 30, "crf": 17, "supersample": 1.5, "sharpen": True, "encoder": "auto"},
}


def cmd_init(d: Path) -> None:
    d.mkdir(parents=True, exist_ok=True)
    p = d / "project.json"
    if p.exists():
        raise SystemExit(f"[!] {p} 已存在，不覆盖")
    p.write_text(json.dumps(SKELETON, ensure_ascii=False, indent=2), encoding="utf-8")
    for sub in ("vo", "work", "out", "assets"):
        (d / sub).mkdir(exist_ok=True)
    print(f"[+] {p}")
    print("    接下来：把录屏放进来改 video.src → probe 抽帧看 crop → 写 segments → run")


# ════════════════════════════════════════════════════════════ CLI
def main() -> None:
    ap = argparse.ArgumentParser(prog="render.py", description="录屏介绍片渲染（配音/字幕/推镜/音效/混音）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="生成 project.json 骨架")
    s.add_argument("dir", type=Path)

    for name, hlp in (("probe", "看录屏信息并抽帧"), ("tts", "生成配音与时间轴"),
                      ("subs", "生成 ass/srt 字幕"), ("render", "合成成片"),
                      ("run", "tts + subs + render 一条龙")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("project", type=Path)
        if name in ("tts", "run"):
            p.add_argument("--force", action="store_true", help="重做已有分段配音")
        if name in ("render", "run"):
            p.add_argument("--preview", type=float, help="只渲染前 N 秒")
            p.add_argument("--bgm", type=Path, help="覆盖 project.json 里的 BGM")
            p.add_argument("--encoder", choices=("auto", "nvenc", "qsv", "cpu"), help="强制指定硬件/软件编码器")
        if name == "probe":
            p.add_argument("--every", type=float, default=5.0, help="抽帧间隔秒数")

    a = ap.parse_args()
    if a.cmd == "init":
        cmd_init(a.dir)
        return

    pr = Project(a.project)
    if a.cmd == "probe":
        stage_probe(pr, a.every)
    elif a.cmd == "tts":
        stage_tts(pr, a.force)
    elif a.cmd == "subs":
        stage_subs(pr)
    elif a.cmd == "render":
        stage_render(pr, a.preview, a.bgm, a.encoder)
    elif a.cmd == "run":
        stage_tts(pr, a.force)
        stage_subs(pr)
        stage_render(pr, a.preview, a.bgm, a.encoder)


if __name__ == "__main__":
    main()
