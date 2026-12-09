# VideoForge · 可组装 AI 代码视频底座 & Skill 武器库

> 收录并抽象 **6 类成熟 AI 视频工作流**的公共底座，彻底告别“每做一类视频就重写一遍配音、配乐、生图、动效、字幕、封面、开源抓取与合规脚本”。
> 所有原子能力（音乐 / 配音口型 / 生图抠图 / `aboutme-pets` 动态桌宠 / Three.js 3D 角色 / OneTake 运镜 / 开源雷达评论区句间精剪 / FFmpeg 录屏反剪 / 合规机检）只维护一份，像乐高一样自由组装，并支持随时新增第 7、8、9 类视频 Skill。

- **开源协议**：[GNU Affero General Public License v3.0 (AGPL-3.0)](./LICENSE)
- **整合来源**：`sprite2video`（2 类：竖屏大肥鱼 + 横屏卡普迪姆）· `know2video`（无边框 OneTake 高密度科普）· `rec2video`（FFmpeg 录屏反剪介绍片）· `addictive-storytelling`（3D 像素大肥鱼口型同步沉浸叙事）

---

## 一、三层可组装架构

```text
videoforge/
├── .agents/skills/                   # 🧩 双层可组装 Agent Skills（自动被 Antigravity / Codex / Claude Code 发现）
│   ├── videoforge/                   #    总控路由：按需选配方，或跨配方自由混搭积木
│   ├── cap-latent-media/             #    [能力1] Latent Audio 配音 + Latent Image 文生图
│   ├── cap-voice-lipsync/            #    [能力2] 静音裁剪 + -16 LUFS + 真实帧轴 + 30fps RMS 口型同步
│   ├── cap-bgm-sfx/                  #    [能力3] BGM 预设/go-music-dl 自动配乐 + 10 音效防撞车轨
│   ├── cap-characters/               #    [能力4] 2D 24槽位半身贴图 / 2D 全身立绘 / Three.js 3D 像素 / aboutme-pets 动态桌宠
│   ├── cap-publish-compliance/       #    [能力5] 4 比例封面 + 全平台合规红线机检 + Faststart 封装
│   ├── cap-oss-scout/                #    [能力6] GitHub 列表一键算分 + B站评论区挖掘 + 图标抓取 + 300-3200Hz 句间精剪
│   ├── cap-media-scout/              #    [能力7] guohuiyuan/media-scout 12站素材检索 × Captae MCP 下载/听写/切片闭环
│   ├── cap-aigc-media/               #    [能力8] Sunburst 生图 (gpt-image-2.6-sunburst) × MiniMax-H3 双卡视频动作迁移
│   ├── vf-vertical/                  #    [01 竖屏信息图] 竖屏大肥鱼强动效信息图（9:16）
│   ├── vf-essay/                     #    [02 横屏方格纸] 横屏卡普迪姆复古方格纸（16:9）
│   ├── vf-know/                      #    [03 无边框科普] 无边框 OneTake 高密度科普（16:9）
│   ├── vf-rec/                       #    [04 录屏精剪] OBS/Recordly 录屏精剪介绍片（GPU直出）
│   ├── vf-3d/                        #    [05 3D像素叙事] 3D 像素演播室 + 冷开局 + 3D 封面墙（9:16）
│   └── vf-oss-rank/                  #    [06 大肥鱼开源榜] 周榜风格 GitHub×B站 双维开源排行榜（16:9）
│
├── tools/                            # 🛠️ 统一 Python 媒体工具箱（零重型依赖，标准库 + FFmpeg）
│   ├── latent_media.py               #    配音与文生图统一底层 CLI
│   ├── sunburst_image.py             #    Sunburst / Narra-Image 生图 CLI（gpt-image-2.6-sunburst，文生图/垫图/批量）
│   ├── minimax_h3.py                 #    MiniMax-H3 双卡视频生成 CLI（CodecOPSD Student /run_video_1，双卡并发队列）
│   ├── tts_pipeline.py               #    一键配音 + -16 LUFS + timeline.json + 主轨拼接 + 30fps lipSync.json
│   ├── generate_sfx.py               #    程序化合成 10 个标准短音效 WAV
│   ├── bgm.py & musicdl.py           #    BGM 拉取（内置预设 / 自定义曲目 / go-music-dl 搜索）
│   ├── sprite_pack/                  #    2D 角色贴图生成、抠图、情绪路由、全身扩展 + fetch_aboutme_pets.py 透明动态精灵表拉取
│   ├── oss_scout/                    #    build_oss_rank_data.py（GitHub列表一键算分出队列）+ 评论区挖掘 + 图标 + 句间精剪
│   ├── media_scout/                  #    guohuiyuan/media-scout 12站并发搜素引擎（与 Captae MCP 无缝对接）
│   ├── screencast/                   #    录屏联系表、首句 LCS≥85% 机检、旁白反剪、推镜、FFmpeg 渲染
│   ├── compliance_check.py           #    国内全平台四类合规红线自动扫描 + MP4 faststart 校验
│   └── faststart_pack.py             #    一键重封装 +faststart 并打印 ffprobe 规格摘要
│
├── src/                              # 🧱 Remotion 4 + Three.js 共享积木库（自由 import 混搭）
│   ├── lib/motion.ts                 #    统一动效核（OneTake 弹簧/光标/追踪镜头 + 震动/脉冲/遮罩升起）
│   ├── types/video.ts                #    跨配方共享类型（ProportionalChapter / SubtitleCue / SfxCue 等）
│   ├── core/                         #    全部可视化积木（src/core/index.ts 统一导出）
│   │   ├── audio/                    #      SfxTrack（10帧防撞车 + 连播降音）· OptionalAudio
│   │   ├── stage/                    #      DynamicBackground · ZhoukanBackground · CameraRig · OneTakeStage · FloatingVideo3D · MacWindow3D · CoverWall3D
│   │   ├── chrome/                   #      TopProgressBar · BottomChapterBar · RunnerChapterBar · TopPixelRunnerBar · BilingualSubtitle · CleanSubtitle
│   │   ├── characters/               #      CharacterSprite（2D Q版）· FullBodyDafeiyu（2D 全身）· VoxelCharacter3D（3D 口型同步）· AboutmePetSprite（aboutme-pets 透明桌宠）
│   │   ├── ranking/                  #      OssRankVideoShell · RankCardScene · SectionInterstitial · AppendixPageScene · RankOpEdScenes · buildOssRankTimeline
│   │   ├── widgets/                  #      CountUpCard · CompareBar · StampBadge · TerminalBox
│   │   └── covers/                   #      BilibiliCover · EditorialCover · ContrastVoxelCover · GitHubShowcaseCover · OssRankCover（16:9/4:3/3:4/9:16）
│   └── videos/_template/             #    最小混搭示范模板（StarterShowcase）
│
├── config/media.json                 # 音色表、BGM 预设、生图默认参数与角色 DNA 单一真相源
└── public/                           # 共享轻量基础素材（10 个标准 SFX + 2 首常用 BGM）
```

---

## 二、6 类视频配方 × 公共积木对照矩阵

| 能力维度                                 |      01 竖屏信息图 (`vf-vertical`)      |  02 横屏方格纸 (`vf-essay`)  |        03 无边框科普 (`vf-know`)        |          04 录屏精剪 (`vf-rec`)          |                  05 3D像素叙事 (`vf-3d`)                  |                 06 大肥鱼开源榜 (`vf-oss-rank`)                 |
| ---------------------------------------- | :---------------------------------------: | :-----------------------------: | :---------------------------------------: | :----------------------------------------: | :----------------------------------------------------------: | :---------------------------------------------------------------: |
| **配音 + `-16 LUFS` + 真实帧轴** |            `tts_pipeline.py`            |       `tts_pipeline.py`       |            `tts_pipeline.py`            |   `rec2video.py` + `latent_media.py`   |           `tts_pipeline.py --stitch --lip-sync`           |           `tts_pipeline.py`（OP/过场/ED 7段短口播）           |
| **素材挖掘 / 数据算分** |                   手动                   |              手动              |                   手动                   |           `screencut` 联系表反剪           |                            手动                            | `cap-oss-scout`（评论区挖掘 + GitHub Scout + 双维算分 + 句间精剪） |
| **BGM 配乐**                       |       `upbeat-anime` / `bgm.py`       | `lofi-editorial` / `bgm.py` |      `lofi-editorial` / `bgm.py`      |        `bgm.py` + `musicdl.py`        |               `lofi-editorial` / `bgm.py`               |       `bgm.py` 分幕配乐（**原片 `rank_item` 强制零叠音**）       |
| **防撞车 SFX**                     |               `SfxTrack`               |          `SfxTrack`          |               `SfxTrack`               |   `public/sfx/` 10 声自动节奏 + 防撞车   |                         `SfxTrack`                         |                           `SfxTrack`                           |
| **主角形态**                       |               2D Q版 24槽位               |           2D 模切贴纸           |          2D 全身立绘（按需出镜）          |               无（实录为主）               |               **Three.js 3D 像素演播室**               |      **`aboutme-pets` 动态精灵表大肥鱼**（仅 OP/过场/ED/封面）      |
| **舞台 / 动效**                    | `DynamicBackground` + `MotionWidgets` |   `paper` + `DieCutCard`   |    `OneTakeGround` + 连续运镜 + 光标    |       `screencut` 反剪 + 点击推镜       | `EditorialSurface` + `FloatingVideo3D` + `CoverWall3D` | `ZhoukanBackground` + 焦糖5行倍率栏 + 18s 带图标/更新日期附页 |
| **进度条 / 字幕**                  |         `TopProgressBar` + 双语         |  `BottomChapterBar` + 黑底条  | `RunnerChapterBar` + `CinemaSubtitle` |            ASS 烧录 + SRT 外挂            |          `TopPixelRunnerBar` + `CleanSubtitle`          |            `RankVoSubtitleBar` + 胶囊信息条 + 附页进度条            |
| **多比例封面**                     |             `BilibiliCover`             |        `BilibiliCover`        |            `EditorialCover`            |              HTML Playwright              |                    `ContrastVoxelCover`                    |                        `OssRankCover`                        |
| **合规 & Faststart**               |          `compliance_check.py`          |     `compliance_check.py`     |          `compliance_check.py`          | `hookcheck.py` + `compliance_check.py` |                   `compliance_check.py`                   |         `compliance_check.py`（**全片零外链域名红线**）         |

---

## 三、快速上手

```powershell
# 1. 安装依赖（Remotion 4 + Three.js + React Three Fiber）
npm install

# 2. 复制并填写密钥（仅保存在本地，已 .gitignore）
Copy-Item keys.env.example keys.env
npm run doctor

# 3. 验证 TypeScript 与本地预览
npm run typecheck
npm run studio
```

### 常用工具链一键命令

```powershell
# 生成配音 + -16 LUFS + 精确时间轴 + 30fps 口型包络
python tools/tts_pipeline.py --script work/demo/script.txt --out-dir work/demo/vo --timeline work/demo/timeline.json --voice voice-120 --stitch public/audio/demo/master_vo.mp3 --lip-sync src/videos/demo/lipSync.json

# 生成/重生成 10 个基础 SFX
npm run sfx:gen

# 渲染前合规红线扫描 + 渲染后 Faststart 封装
python tools/compliance_check.py work/demo/script.txt --mp4 out/Demo/Demo.mp4
python tools/faststart_pack.py out/Demo/Demo.mp4
```

---

## 四、后续如何持续扩展新视频 Skill

以后想新增第 6、7、8 类视频风格时，**无需再建新仓库或复制脚本**：

1. 在 `.agents/skills/vf-<新短名>/SKILL.md` 写明该风格的节奏、版式以及引用的 `cap-*` 能力与 `src/core` 组件；
2. 若新风格诞生了通用的 React/Three.js 组件或 Python 工具，直接沉淀进 `src/core/` 或 `tools/` 并在 `src/core/index.ts` 导出；
3. 在 `.agents/skills/videoforge/SKILL.md` 的路由表中加一行即可被 AI Agent 自动调度与自由混搭。

---

## 五、开源协议与致谢

- 连续运镜与反 PPT 留白哲学致敬 [feitangyuan/onetake](https://github.com/feitangyuan/onetake)。
- 动作绑定防撞车 SFX 与语音驱动帧数理念致敬 [Cuongyd196/remotion-cuongit-template](https://github.com/Cuongyd196/remotion-cuongit-template)。
- 大肥鱼透明 WebP 动态桌宠精灵表素材来自 [hunmer/aboutme-pets](https://github.com/hunmer/aboutme-pets)。
- 多源素材并发检索与版权许可标注模块整合自 [guohuiyuan/media-scout](https://github.com/guohuiyuan/media-scout)，下载与转写无缝对接本地 `Captae` MCP。
- 《大肥鱼开源榜》双维计分与经典版式致敬《周刊哔哩哔哩排行榜》。
- 本项目所有原创代码、脚本与 Skill 规范均基于 **GNU Affero General Public License v3.0 (AGPL-3.0)** 开源，完整条款见 [LICENSE](./LICENSE)。
