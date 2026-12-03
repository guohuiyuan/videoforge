---
name: cap-publish-compliance
description: "VideoForge 原子能力 5：一视频一目录交付规范、4 规格封面渲染（16:9 / 4:3 / 3:4 / 9:16）、分平台标题与空降简介模板、以及四类国内平台合规红线 + Faststart 自动机检。"
display_name: "能力 · 多比例封面、合规机检与全平台交付"
version: 1.0.0
license: AGPL-3.0
tags: [capability, cover, compliance, faststart, bilibili, xiaohongshu, douyin]
---

# cap-publish-compliance · 合规底线与全平台发布包

**核心原则：成片与封面按国内最严机审标准一次做到位（一版全平台通用），开源链接、完整仓库路径与具体海外模型版本统一收口到 B 站 / YouTube / X 的简介中。**

## 一、统一交付目录规范（一视频一目录）
```text
out/<CompId>/
├── <CompId>.mp4          # 已做 +faststart 与 -16 LUFS 的最终成片
├── cover-16x9.png        # 1920×1080（B站主封面 / YouTube）
├── cover-4x3.png         # 1440×1080（B站首页推荐流防裁切）
├── cover-3x4.png         # 1080×1440（小红书 / 竖版信息流）
├── cover-9x16.png        # 1080×1920（抖音 / 视频号 / B站竖屏）
├── publish.md            # 分平台标题 + 精准 MM:SS 章节空降 + 标签 + 置顶评论
└── qa/                   # 抽帧视觉验收图
```

## 二、内置 3 套封面组件（按需任选）
- `BilibiliCover`（贴图强互动高对比风，`16:9 / 4:3 / 3:4`）
- `EditorialCover`（无边框电影海报极简风，`16:9 / 4:3 / 3:4`）
- `ContrastVoxelCover`（数据反差双卡片 + 3D 像素大肥鱼，`16:9 / 4:3 / 3:4 / 9:16`）
- 录屏 HTML 封面：`tools/screencast/cover.py`

## 三、交付前必跑两道自动机检

```powershell
# 1. 封装 +faststart 并输出 ffprobe 流摘要（防止小红书报「无视频流信息」）
python tools/faststart_pack.py out/<CompId>/<CompId>.mp4

# 2. 扫描脚本/数据/字幕与成片（检查 4 类红线：网址域名 / 微信QQ私域词 / 海外模型直呼 / faststart）
python tools/compliance_check.py work/<topic>/script.txt src/videos/<topic>/data.ts --mp4 out/<CompId>/<CompId>.mp4
```

## 四、分平台标题字数红线
- **B 站**：3 组风格备选（数据反差 / 干货直给 / 心理悬念），不硬卡短字数；简介必带精准 `MM:SS` 章节空降与 5–8 个空格分隔 `#标签`。
- **小红书**：严格 **≤ 20 字**（含标点与空格），正文禁外链、禁私域词、禁海外模型名。
- **抖音**：严格 **< 30 字**。
- **视频号**：**6–16 字**短标题。
