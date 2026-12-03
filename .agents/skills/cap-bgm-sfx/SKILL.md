---
name: cap-bgm-sfx
description: "VideoForge 原子能力 3：统一管理背景音乐（内置 Lo-Fi/轻快预设曲库 + go-music-dl 自动搜歌拉取）与 10 种零依赖合成短音效，配合 Remotion 防撞车 SfxTrack 与缺失兜底 OptionalAudio。"
display_name: "能力 · BGM 配乐与防撞车音效"
version: 1.0.0
license: AGPL-3.0
tags: [capability, bgm, sfx, audio, go-music-dl, remotion]
---

# cap-bgm-sfx · BGM 与帧级防撞车 SFX 系统

## 1. BGM 背景音乐（两条路径）
- **内置预设（开箱即用，见 `config/media.json`）**：
  - `public/audio/bgm/lofi-editorial.mp3`：舒缓 Lo-Fi 铺底（推荐科普、深度拆解、横屏长文，音量 `0.10–0.12`）
  - `public/audio/bgm/upbeat-anime.mp3`：轻快二次元纯音乐（推荐竖屏快节奏工具安利，音量 `0.11`）
- **动态搜歌（来自 `rec2video`）**：
  - `tools/bgm.py` + `tools/musicdl.py` 支持指定本地曲子或按关键词从 `go-music-dl` 拉取新曲（无在线服务时自动拉本地临时实例）。

## 2. 10 种标准短音效（零版权、程序化合成）
已预置在 `public/sfx/`，若缺失或重生成运行：
```powershell
npm run sfx:gen
# 等价于: python tools/generate_sfx.py -o public/sfx
```
内置 10 声：`whoosh`（转场甩镜，自动提前 5 帧对齐撞击点）、`pop`（卡片弹出）、`ding`（高光提示）、`sparkle`（揭晓/亮点）、`tick`（计数/进度）、`stamp`（印章结论）、`thud`（重击砸字）、`mallet`（节奏点）、`click`（光标点击）、`chime`（收官和弦）。

## 3. Remotion 组件调用
```tsx
import { OptionalAudio, SfxTrack, type SfxCue } from "../../core";

// 防撞车音效轨（内置最小 10 帧间隔 + 连续同类音效自动 x0.65 降音）
<SfxTrack cues={sfxCues} />

// 缺失不崩溃的背景音乐轨（自动探测资源是否存在）
<OptionalAudio src="audio/bgm/lofi-editorial.mp3" loop volume={0.11} />
```
