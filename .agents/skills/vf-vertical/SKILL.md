---
name: vf-vertical
description: "模板 1「竖屏信息图」（原 recipe-sprite-vertical）：9:16 竖屏强动效信息图科普 / GitHub 工具安利。变色动态背景 + 顶部进度条/NO.xx 标题 + 双语扫金字幕 + 底部/角落 2D Q版大肥鱼情绪贴图 + MotionWidgets 数据动效。"
display_name: "01 · 竖屏信息图"
version: 1.0.0
license: AGPL-3.0
tags: [vf-template, 竖屏信息图, 模板1, dafeiyu, vertical, 9x16, github, explainer]
---

# 01 · 竖屏信息图（`vf-vertical` · `1080×1920`, 30fps）

适用场景：GitHub 开源项目推荐、工具安利、60–100 秒高节奏干货科普。

## 组装清单（零造轮子复用）
- **底座能力**：`cap-voice-lipsync`（`voice-120`）+ `cap-bgm-sfx`（`upbeat-anime.mp3` + 10 音效）+ `cap-characters`（形态 A：2D Q版 24槽位贴图 + QQ秀路由）+ `cap-publish-compliance`
- **Core 组件**：
  - 舞台：`DynamicBackground`（每幕切换 `sunburst` / `grid3d` / `spectrum` / `coderain` 与主题色）+ `CameraRig`
  - 导航 & 字幕：`TopProgressBar`（`NO.xx` 胶囊 + 粗描边大标题）+ `BilingualSubtitle`（卡拉OK扫金中文 + 英文副字幕）
  - 角色：`CharacterSprite`（默认 `placement="bottom"`，遇大卡片自动切 `placement="corner"` 缩至右下角；10s+ 长幕支持幕内双表情切换）
  - 数据组件：`CountUpCard`、`CompareBar`、`StampBadge`、`TerminalBox`
  - 封面：`BilibiliCover`（`16:9 / 4:3 / 3:4`）

## 导演节奏要点
1. 若为 GitHub 项目：严格核对真实 Star 数与 README 能力，严禁编造功能；画面与封面严禁出现 `github.com` 网址或 `owner/repo` 路径（统一放进 B站简介）。
2. 先用 `tools/sprite_pack/match_script.py` 产出情绪路由草稿，再用 `tools/tts_pipeline.py` 生成真实 `-16 LUFS` 音频与帧轴。
3. 抽帧验收 `out/<CompId>/qa/` 确认 Q版贴图不遮挡文字与卡片，再渲染并过 `tools/compliance_check.py` 与 `tools/faststart_pack.py`。
