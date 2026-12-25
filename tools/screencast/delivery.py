"""Validation and handoff shared by vf-rec build and check."""

from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

from cover import SIZES

RATIOS = ("16x9", "4x3", "3x4", "9x16")
TAG = re.compile(r"#[^\s#]+")
PLACEHOLDER = re.compile(
    r"^(?:待填.*|TODO|TBD|标题|简介|发布标题|话题标签|[.。…]+)$", re.I
)


def publish_copy(path: Path, title: str) -> tuple[str, str, str]:
    """Read the public part only. Chapters, sources and production notes stay private."""
    text = path.read_text("utf-8-sig").strip()
    heading, _, rest = text.partition("\n")
    if not heading.startswith("# "):
        raise ValueError("publish.md 首行应为 # 发布标题")
    headline = heading[2:].strip()
    if not headline or PLACEHOLDER.fullmatch(headline):
        raise ValueError("publish.md 缺少发布标题")
    if not title or (headline != title and not headline.startswith(title + "｜")):
        raise ValueError("发布标题与工程 title 不一致，可用全角竖线 ｜ 追加平台后缀")
    body, topics = [], []
    for line in rest.splitlines():
        line = line.strip()
        if re.match(r"^#{2,}\s", line):
            if line in ("## 简介", "## 话题", "## 标签", "## 话题标签"):
                continue
            break
        if line.startswith("#") and all(TAG.fullmatch(t) for t in line.split()):
            topics.extend(line.split())
            break
        body.append(line)
    intro = "\n".join(body).strip()
    if not intro or PLACEHOLDER.fullmatch(intro):
        raise ValueError("publish.md 缺少正文简介")
    if not topics or any(PLACEHOLDER.fullmatch(t[1:]) for t in topics):
        raise ValueError("publish.md 简介后需要单独一行 #话题 标签")
    return headline, intro, " ".join(topics)


def media_streams(path: Path) -> list[dict]:
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"缺少或为空 {path.name}")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(path)],
        capture_output=True,
        timeout=30,
    )
    if result.returncode:
        raise ValueError(f"媒体文件无法读取 {path.name}")
    return json.loads(result.stdout)["streams"]


def check_cover(path: Path, ratio: str) -> None:
    streams = media_streams(path)
    if not streams:
        raise ValueError(f"无法识别封面 {path.name}")
    stream = streams[0]
    w, h = SIZES[ratio][:2]
    if stream.get("codec_name") != "png" or stream["width"] * h != stream["height"] * w:
        raise ValueError(f"{path.name} 需要 {ratio} 比例的 PNG")
    decoded = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        timeout=30,
    )
    if decoded.returncode:
        raise ValueError(f"封面损坏 {path.name}")


def check_music(base: Path, bgm: dict) -> str:
    src = bgm.get("src")
    if not src and bgm.get("off") is True:
        return "按要求关闭"
    if not src or not (base / src).is_file():
        raise ValueError("缺少 BGM 文件，请选择授权曲目，明确要求无配乐时用 bgm --off")
    gain = float(bgm.get("volume", 0.10))
    if not math.isfinite(gain) or gain <= 0:
        raise ValueError("BGM 音量无效")
    track = base / src
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-t",
            "3",
            "-i",
            str(track),
            "-vn",
            "-af",
            f"volume={gain},volumedetect",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        timeout=30,
    )
    match = re.search(rb"mean_volume:\s*(-?[\d.]+) dB", result.stderr)
    if result.returncode or not match:
        raise ValueError(f"BGM 无法解码 {track.name}")
    level = float(match[1])
    if level < -60:
        raise ValueError(f"BGM 开头 3 秒过静（{level} dBFS），请裁掉静音或调整音量")
    return f"{track.name}，音量 {gain:g}，前 3 秒约 {level:g} dBFS（淡入前）"


def check_package(folder: Path, video: Path, title: str) -> str:
    errors = []
    try:
        streams = media_streams(video)
        if not {"audio", "video"} <= {s["codec_type"] for s in streams}:
            errors.append("成片需要同时包含视频流和音频流")
    except ValueError as exc:
        errors.append(str(exc))
    covers = {r: folder / f"cover-{r}.png" for r in RATIOS}
    for ratio, path in covers.items():
        try:
            check_cover(path, ratio)
        except ValueError as exc:
            errors.append(str(exc))
    try:
        headline, intro, tags = publish_copy(folder / "publish.md", title)
    except FileNotFoundError:
        errors.append("缺少 publish.md（发布标题、简介、话题标签）")
    except ValueError as exc:
        errors.append(str(exc))
    if errors:
        raise ValueError("\n".join(errors))

    def link(label, path):
        return f"[{label}]({path.resolve().as_posix().replace(' ', '%20')})"

    links = " · ".join(link(k.replace("x", ":"), v) for k, v in covers.items())
    return "\n\n".join(
        [
            link("观看成片", folder / video.name),
            f"**标题**\n\n{headline}",
            "!" + link("横版封面", covers["16x9"]),
            links,
            f"**简介**\n\n{intro}",
            tags,
        ]
    )
