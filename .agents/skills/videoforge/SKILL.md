---
name: videoforge
description: "VideoForge 视频工坊总控导演 Skill：统一调度 8 个共享原子能力（配音口型、BGM/防撞车音效、四形态2D/3D/桌宠角色、OneTake/Three.js/周榜动效、GitHub列表一键算分与句间精剪、Media Scout多源搜素×Captae下载听写、Sunburst生图×MiniMax-H3双卡视频动作迁移、多比例封面与合规交付）与 6 类成熟视频配方，支持按一句话需求直接套配方或自由混搭任意积木。"
display_name: "VideoForge · 可组装 AI 视频总控导演"
version: 1.2.0
license: AGPL-3.0
tags: [videoforge, remotion, threejs, ffmpeg, video-router, skills, composable]
---

# VideoForge · 可组装视频总控路由

不再为每类视频重复造轮子：所有**底座能力（`cap-*`）**只维护一份，所有**视频模板（`vf-*`）**只描述版式、节奏与编排，二者可以任意自由组装。

---

## 一、6 类标准模板快速路由表

直接说 **“用模板1~6”**、**中文短名**（如“做大肥鱼开源榜”“用录屏精剪”）或 **短代号**（如 `vf-oss-rank`、`vf-rec`）即可调度：

| 编号 | 短名 | Skill 代号 | 适用场景 | 默认画幅 | 舞台 & 动效 | 默认角色 & 配音 | 进度条 & 字幕 |
|---|---|---|---|---|---|---|---|
| **01** | **竖屏信息图** | `vf-vertical` | GitHub 工具安利 / 快节奏竖屏信息图 | `1080×1920` | `DynamicBackground` + `MotionWidgets` | 2D Q版贴图（24槽位） + `voice-120` | `TopProgressBar` + `BilingualSubtitle` |
| **02** | **横屏方格纸** | `vf-essay` | 长文解读 / 实测吐槽 / 复古杂谈 | `1920×1080` | `DynamicBackground(paper)` + 截图/图表 | 2D 贴纸立绘（QQ秀情绪路由） + `evil-neuro-cn` | `BottomChapterBar` + 黑底单行字幕 |
| **03** | **无边框科普** | `vf-know` | 高知识密度科普 / 方法论 / 术语教学 | `1920×1080` | `OneTakeGround(dusk/paper)` + 连续运镜 + 真实光标 | 2D 全身立绘按需 30–50% 出镜 + `voice-120` | `RunnerChapterBar`（底部奔跑小人） + `CinemaSubtitle` |
| **04** | **录屏精剪** | `vf-rec` | OBS / Recordly 录屏 → 介绍片（GPU 直出） | `1920×1080` | 联系表体检 + 旁白反剪 + 点击推镜 | 纯实录画面 + `voice-120`（首句=标题原句） | 外挂 SRT + 烧录 ASS + `repo-page` 白底封面 |
| **05** | **3D像素叙事** | `vf-3d` | 沉浸叙事 / 心理学 / 爆款深度拆解 | `1080×1920` | 4s 原声冷开局 + `EditorialSurface` + `FloatingVideo3D` + `CoverWall3D` | **Three.js 3D 像素大肥鱼演播室（30fps 口型同步）** + `voice-120` | `TopPixelRunnerBar`（顶部安全区下方） + `CleanSubtitle` |
| **06** | **大肥鱼开源榜** | `vf-oss-rank` | 领域开源项目双维排行榜（GitHub × B站） | `1920×1080` | `ZhoukanBackground` + 焦糖5行倍率计分栏 + 18s附页 + 原视频零BGM叠音 | **`aboutme-pets` 动态精灵表大肥鱼（仅OP/过场/ED/封面）** + `voice-120` | `RankVoSubtitleBar` + 胶囊信息条 + `OssRankCover` |

---

录屏精剪以及已有录屏工程的修改，始终回到 [vf-rec 的执行与交付清单](../vf-rec/SKILL.md#每次执行与交付)。先查配乐预设和 go-music-dl 配置，正式交付通过 `rec2video.py check` 后直接展示成片、标题、封面、简介和话题。

## 二、自由混搭（Lego 组装示例）

用户说任何组合需求，直接跨模板取对应积木即可，无需新建仓库：
- *“用 `vf-know` 的无边框美学，但主角换成 3D 像素大肥鱼口型同步”*
  → `OneTakeGround` + `VoxelDaFeiYuStudio`（自动适配 16:9！）+ `tools/tts_pipeline.py --stitch --lip-sync` + `RunnerChapterBar`
- *“先用 `vf-rec` 把录屏反剪对齐，再放进 `FloatingVideo3D` 做竖屏深度拆解”*
  → `tools/screencast/screencut.py` 产出净区精剪片段 → `FloatingVideo3D` 零裁切嵌入 9:16 舞台
- *“用 `vf-vertical` 做工具安利，但 BGM 自动从 `go-music-dl` 拉轻快曲子”*
  → `tools/bgm.py` + `DynamicBackground` + `CharacterSprite` + `SfxTrack`
- *“做一期《大肥鱼开源榜》音乐播放器专场，给一份 GitHub 仓库列表直接自动算分并下视频”*
  → `cap-oss-scout`（`build_oss_rank_data.py` 一键调用 `media-scout` 搜 B站 + 双维算分 + 图标 + `captae_download_queue.json`）+ `cap-media-scout`（`captae.download` / `share_video`）+ `sentence_cut.py` + `OssRankVideoShell` + `DafeiyuPet`
- *“给任意科普/叙事视频找免费商用空镜、透明 PNG、中文表情包或案例视频并自动下载”*
  → `cap-media-scout`（`tools/media_scout/media_scout.py search ... --json` 拿 `captae_url` → `captae.download` / `captae.share_video`）
- *“把 `aboutme-pets` 动效大肥鱼放进 `vf-know` 科普过场里，顺便用评论区挖掘抓观众痛点”*
  → `OneTakeGround` + `DafeiyuPet` + `tools/oss_scout/bilibili_comments.py`
- *“用大肥鱼形象复刻一条爆款口播/名场面短视频，还原动作表情并配上 `voice-120` 配音”*
  → `cap-aigc-media`（`tools/sunburst_image.py` 场景/基准图 + `tools/minimax_h3.py batch` 双卡动作迁移）+ `cap-voice-lipsync`（`tools/tts_pipeline.py --voice voice-120`）+ Remotion / Hypit 包装合成

---

## 三、标准 5 步执行铁律（所有配方通用）

1. **配音定帧（禁止估时长）**：先跑 `cap-voice-lipsync`（`tools/tts_pipeline.py`），以 `-16 LUFS` 后的真实 `ffprobe` 时长反推每幕帧数；3D 角色加 `--stitch --lip-sync`。
2. **音乐与防撞车音效**：跑 `cap-bgm-sfx`，保证 `public/sfx/` 10 音效就绪，Remotion 中统一用 `SfxTrack`（10 帧防撞车 + 连播降音）与 `OptionalAudio`。
3. **角色按需装配**：按 `cap-characters` 选择 2D 半身贴图、2D 全身立绘或 Three.js 3D 像素角色。
4. **视觉抽帧验收**：渲染成片前必先 `npx remotion still` 抽 4–6 帧与多比例封面，肉眼检查零遮挡、零裁脸、零文字溢出。
5. **一版合规 + Faststart 交付**：渲染后跑 `tools/compliance_check.py` 与 `tools/faststart_pack.py`，所有产物统一落盘在 `out/<CompId>/`（视频 + 多比例封面 + `publish.md`）。

---

## 四、如何添加第 7、8、9 类新视频 Skill

只需新建 `.agents/skills/vf-<你的新短名>/SKILL.md`，声明：
1. 选用的画幅与风格特征；
2. 复用的底座能力（引用 `cap-voice-lipsync` / `cap-bgm-sfx` / `cap-characters` / `cap-oss-scout` / `cap-publish-compliance`）；
3. 选用的 `src/core` 积木组件（如有全新视觉组件，沉淀回 `src/core/` 供未来共享）；
4. 在本表新增一行注册即可。
