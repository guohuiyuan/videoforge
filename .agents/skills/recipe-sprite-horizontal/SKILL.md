---
name: recipe-sprite-horizontal
description: "视频配方 2（来自 sprite2video 横屏卡普迪姆风）：16:9 横屏复古米色方格纸叙事/长文解读/实测吐槽。底部全宽章节导航条 + 截图/图表/DieCutCard + 右侧情绪贴纸立绘 + 黑底条中文字幕。"
display_name: "配方 02 · 横屏卡普迪姆复古方格纸"
version: 1.0.0
license: AGPL-3.0
tags: [recipe, sprite2video, capdim, horizontal, 16x9, essay, review]
---

# 配方 02 · 横屏卡普迪姆复古叙事（`1920×1080`, 30fps）

适用场景：长文章/Markdown 深度拆解、观点杂谈、产品实测吐槽（2–3 分钟叙事）。

## 组装清单（零造轮子复用）
- **底座能力**：`cap-voice-lipsync`（默认 `evil-neuro-cn`，可换 `voice-120`）+ `cap-bgm-sfx`（`lofi-editorial.mp3` + 10 音效）+ `cap-characters`（形态 A：白边模切贴纸立绘 + QQ秀情绪路由）+ `cap-publish-compliance`
- **Core 组件**：
  - 舞台：`DynamicBackground(variant="paper")`（温暖复古米色方格纸 `#e8e6d8`）+ `CameraRig` + `DieCutCard` + `AnimatedCursor`
  - 导航 & 字幕：`BottomChapterBar`（底部全宽黑底高亮章节栏）+ `BilingualSubtitle`（黑底白字单行清晰中文字幕）
  - 角色：`CharacterSprite`（`placement="right"` 或 `"left"`，随情绪高频切换）
  - 数据组件：`CountUpCard`、`CompareBar`、`StampBadge`、`TerminalBox`
  - 封面：`BilibiliCover`（`16:9 / 4:3 / 3:4`）

## 导演节奏要点
1. 引用网页/文章/聊天截图前必须肉眼检查并裁掉底栏点赞/评论/地址栏/水印。
2. 遵循“反串圆回”或“数据反差”结构，每 10–15 秒用 `DieCutCard` / `CompareBar` / `StampBadge` 切换视觉锚点，避免站桩念稿。
3. 支持随时混搭 `recipe-know-explainer` 的 `OneTakeCursor` 或 `recipe-voxel-3d` 的 3D 像素角色。
