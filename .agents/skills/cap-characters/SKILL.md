---
name: cap-characters
description: "VideoForge 原子能力 4：统一管理四种可自由替换的主角形态——① 2D Q版 24槽位半身贴图库 + QQ秀情绪路由；② 2D 可扩展全身立绘；③ 纯 Three.js 3D 像素大肥鱼（支持 30fps 音频口型同步与 3D 演播室）；④ hunmer/aboutme-pets 透明 WebP 动态精灵表看板娘（12 组连贯动作，开箱即用）。"
display_name: "能力 · 2D贴图 / 全身立绘 / 3D像素 / aboutme-pets动态桌宠"
version: 1.1.0
license: AGPL-3.0
tags: [capability, character, sprite, fullbody, threejs, voxel, lip-sync, aboutme-pets, dafeiyu]
---

# cap-characters · 四形态角色资产与组件库

根据视频风格自由选择或混搭以下四种角色形态，无需重造角色工具链：

## 形态 A：2D Q 版半身贴图库（24 槽位 + QQ 秀情绪路由）
适用：`vf-vertical`（01 竖屏信息图）、`vf-essay`（02 横屏方格纸）。
```powershell
# 1. 生成 2x2 表情网格（先出 1 组 grid_core 验收一致性，再补齐）
python tools/sprite_pack/generate_pack.py --name dafeiyu-chibi --mode grid_2x2 --groups grid_core --seed 20261126

# 2. 自动切片 + 外围泛洪去背（保白衣与眼白）+ 底部中心锚点对齐 + 生成 manifest.json
python tools/sprite_pack/process_sprites.py --pack public/characters/dafeiyu-chibi

# 3. 台词自动路由情绪贴图、微动效与音效
python tools/sprite_pack/match_script.py --manifest public/characters/dafeiyu-chibi/manifest.json --script work/<topic>/script.txt -o work/<topic>/routed.json
```
Remotion 组件：`import { CharacterSprite } from "../../core";`

## 形态 B：2D 可扩展全身立绘（按需 30%–50% 出镜）
适用：`vf-know`（03 无边框科普）。锁定 `config/media.json` 中的 `character.generationPrompt.dna` 与 `baseSeed`：
```powershell
python tools/sprite_pack/generate_fullbody.py --help
```
Remotion 组件：`import { FullBodyDafeiyu } from "../../core";`

## 形态 C：纯 Three.js 3D 像素大肥鱼（零生图成本 + 30fps 真口型同步）
适用：`vf-3d`（05 3D像素叙事），也可自由混搭进 16:9 横屏科普或任意多比例封面！
```tsx
import { VoxelDaFeiYuStudio, VoxelDaFeiYuCanvas, VoxelChekhovGunCanvas } from "../../core";
import lipSync from "./lipSync.json";

// 全屏 3D 演播室（自动适配 9:16 竖屏与 16:9 横屏 + 3D 书桌/咖啡杯/场记板）
<VoxelDaFeiYuStudio pose="explain" globalFrame={frame} theme="lavender" floatProp="bulb" lipSync={lipSync} />

// 透明背景 3D 角色浮层 / 封面专用（<Still> 中务必传 noEntrance 避免第 0 帧缩放到 0.02）
<VoxelDaFeiYuCanvas pose="thinking" globalFrame={220} facing="left" floatProp="question" noEntrance />
```
支持 7 种动作：`thinking` / `explain` / `point` / `shock` / `clap` / `celebrate` / `wave`。

## 形态 D：`hunmer/aboutme-pets` 透明 WebP 动态精灵表看板娘（大肥鱼桌宠）
适用：`vf-oss-rank`（06 大肥鱼开源榜），也可自由混搭进任意 OP、章节过场、片尾互动或多比例封面！
已预置 12 组精选透明动画精灵表 + `avatar.webp` 在 `public/pets/`（`wave` / `mutter` / `detective` / `dance` / `shock` / `conductor` / `coding` / `cheer` / `celebrate` / `bubble` / `curtsy` / `idle`），支持随时从 GitHub 仓库拉取或扩展更多动作：

```powershell
# 查看远程动作包全部动作（dsh / dsh1 等）
python tools/sprite_pack/fetch_aboutme_pets.py --list-pack dsh1

# 一键拉取/补齐默认 12 组动作并生成标准 manifest.json（自动兼容 dsh 小写与 dsh1 PascalCase 字段）
python tools/sprite_pack/fetch_aboutme_pets.py --out-dir public/pets

# 追加新动作（格式：slug:pack:中文动作名）
python tools/sprite_pack/fetch_aboutme_pets.py --add coffee:dsh:喝咖啡摸鱼
```

Remotion 组件（基于 `<Img>` + 确定性 `translate3d`，零闪烁且原生支持 `<Still>` 定帧）：
```tsx
import { AboutmePetSprite, DafeiyuPet } from "../../core";

// 动态播放在过场 / OP / ED（严禁挡住高密度计分栏或核心数据表）
<DafeiyuPet action="detective" width={1040} bob />

// 静态封面定帧（在 <Still> 中传 stillFrame 锁定最佳动作帧）
<AboutmePetSprite action="cheer" width={920} stillFrame={18} />
```
> **素材来源与鸣谢**：透明动态桌宠素材来自开源仓库 `hunmer/aboutme-pets`，片尾与发布简介请规范标注 `hunmer/aboutme-pets`（发国内严审平台时仅写仓库名、不贴 `github.com` 网址）。
