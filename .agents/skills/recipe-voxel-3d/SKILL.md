---
name: recipe-voxel-3d
description: "视频配方 5（来自 addictive-storytelling）：9:16 竖屏沉浸式叙事与爆款拆解。4 秒原片原声冷开局 + 纯 Three.js 3D 像素大肥鱼演播室（30fps 音频 RMS 口型同步）+ 12 封面 3D 透视飞掠墙 + 零裁切 3D 悬浮画框 + 顶部安全区像素奔跑等比进度条 + 4 比例 3D 封面。"
display_name: "配方 05 · 3D 像素口型同步沉浸叙事"
version: 1.0.0
license: AGPL-3.0
tags: [recipe, voxel-3d, threejs, lip-sync, 9x16, storytelling, remotion]
---

# 配方 05 · 3D 像素大肥鱼沉浸叙事（`1080×1920`, 30fps）

适用场景：爆款方法论深度拆解、心理学/认知科普、高留存叙事节奏视频（2–5 分钟）。

## 组装清单（零造轮子复用）
- **底座能力**：
  - `cap-voice-lipsync`：`tools/tts_pipeline.py --voice voice-120 --cold-open-sec 4.2 --stitch ... --lip-sync ...`（1.00x 原声无失真 + 自动生成 30fps 嘴型包络）
  - `cap-bgm-sfx`：`lofi-editorial.mp3` + 10 音效 `SfxTrack`（BGM 与进度条均在冷开局结束后入场）
  - `cap-characters`：形态 C（纯 Three.js `VoxelDaFeiYuStudio` + `VoxelDaFeiYuCanvas` + `VoxelChekhovGunCanvas`）
  - `cap-publish-compliance`：`ContrastVoxelCover` 一键出 4 比例封面（`16:9 / 4:3 / 3:4 / 9:16`）
- **Core 组件**：
  - 舞台：`EditorialSurface`（`cream / mint / sky / blush / dark / chalkboard / blackout` 按章节切换，避免单一背景疲劳）+ `FloatingVideo3D`（横屏采访/TED/空镜严格保持原生比例零裁脸）+ `MacWindow3D` + `CoverWall3D`（12 封面 3D 透视墙）+ `HairlinePointer3D`
  - 导航 & 字幕：`TopPixelRunnerBar`（固定在 B站竖屏顶部安全区下方 `Y: 152px`，按真实章节帧数严格等比切分，自动适配深浅背景极性）+ `CleanSubtitle`（白字深描边无黑底框）

## 导演节奏铁律
1. **原片原声冷开局**：前 3–5 秒直接播最具反差感的原片原声抓人，再由 3D 演播室大肥鱼接管抛出核心悬念，随后接 `CoverWall3D` 3D 封面墙炸场引出主题。
2. **素材零重复、横屏零裁切**：所有外部片段按镜切分唯一使用；横屏素材一律进 `FloatingVideo3D` 指定真实 `aspectRatio`（如 `16/9`、`1080/594`）。
3. **3D 封面防缩点**：在 `<Still>` 中使用 `VoxelDaFeiYuCanvas` 时务必传 `noEntrance`（避免第 0 帧入场弹簧将角色缩成 `0.02` 小点），并用 `--gl=angle` 渲染。
