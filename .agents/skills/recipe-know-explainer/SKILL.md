---
name: recipe-know-explainer
description: "视频配方 3（来自 know2video）：16:9 高知识密度无边框科普导演。去框框 70% 留白、dusk/paper 双色电影换气、全画幅实景实演、OneTake 连续运镜与真实光标因果驱动、底部奔跑小人等比进度条、2D 全身立绘按需 30–50% 克制出镜。"
display_name: "配方 03 · 无边框 OneTake 高密度科普"
version: 1.0.0
license: AGPL-3.0
tags: [recipe, know2video, onetake, borderless, explainer, 16x9, fullbody]
---

# 配方 03 · 无边框 OneTake 高密度科普（`1920×1080`, 30fps）

适用场景：技术方法论、术语教学、硬核原理可视化、可收藏速查指南。

## 组装清单（零造轮子复用）
- **底座能力**：`cap-voice-lipsync`（`voice-120`）+ `cap-bgm-sfx`（`lofi-editorial.mp3` 0.11 + 动作绑定 `SfxTrack`）+ `cap-characters`（形态 B：`FullBodyDafeiyu`，也可无缝替换为形态 C `VoxelDaFeiYuStudio`）+ `cap-publish-compliance`
- **Core 组件**：
  - 舞台：`OneTakeGround`（每 15–30 秒在 `dusk` / `paper` 间视觉换气）+ `OneTakeTransition`（`dolly-in / pan-left / whip-right / zoom-out / iris`）+ `OneTakeCursor` + `HairlinePointer` + `FloatingCornerLabel`
  - 导航 & 字幕：`RunnerChapterBar`（底部无边框悬浮分段等比进度条 + `sprite`/`vector` 双模式奔跑小人，章节名必须具象直给，禁用“钩子/总览/结尾”等黑话）+ `CinemaSubtitle`（抬升避让奔跑小人）
  - 角色：`FullBodyDafeiyu`（严格 **30%–50% 按需出镜**，高密度实演镜头让主角隐身把空间 100% 留给知识）
  - 封面：`EditorialCover`（无边框电影海报风，`16:9 / 4:3 / 3:4`）

## 六大美学纪律
1. **反 PPT 去框框**：严禁堆砌圆角仪表盘卡片与厚重顶底栏；用色块涂亮与 1px 瑞士分割线建立层级。
2. **总—分—总独立闭环**：0–3 秒强反差破题 → 一屏知识地图 → 逐项全画幅实演 → 终极速查海报收官；严禁出现“下期再讲/系列第一期”。
3. **干货流标题 + 一版合规**：渲染后跑 `tools/faststart_pack.py` 与 `tools/compliance_check.py`。
