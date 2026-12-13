---
name: vf-oss-rank
description: "模板 6「大肥鱼开源榜」：致敬经典《周刊哔哩哔哩排行榜》视觉与节奏的领域开源项目排行榜（16:9 横屏）；集成评论区争议挖掘、GitHub 开源雷达、GitHub × B 站双维透明公式算分、经典焦糖奶茶 5 组双行倍率计分栏、aboutme-pets 大肥鱼动态过场看板娘、300–3200Hz 人声谷点句间停顿精剪、18 秒带图标与更新日期的附页观察名单，以及全片零外链小红书/B站一版通发规范。"
display_name: "06 · 大肥鱼开源榜"
version: 1.0.0
license: AGPL-3.0
tags: [vf-template, 大肥鱼开源榜, 模板6, 开源排行榜, 周刊, oss-rank, aboutme-pets, scout, remotion]
---

# 06 · 大肥鱼开源榜（`vf-oss-rank` · `1920×1080`, 经典周榜双维算分风）

**栏目定位**：在大造轮子时代，按细分领域（如 Snipaste 截图平替、开源播放器、本地笔记、下载器等）结合 **GitHub 开源维 × B 站单项目最高播专题视频互动维** 透明算分，统计出观众心目中最好的开源项目。

> **⚠️ 强前置依赖（缺一不可）**：本模板依赖 **`media-scout`**（已内置 `tools/media_scout/`，负责按项目搜 B 站专题视频）与本地 **`captae` MCP**（负责下载原片、`share_video` 听写看关键帧、`search_cues`/`get_cues` 找台词时间点）。开工前务必确认：
> 1. `python tools/media_scout/media_scout.py doctor` 可运行（需更好防风控可在 `.env` 配 `BILIBILI_COOKIE`）；
> 2. 当前 Agent 环境已挂载 `captae` MCP（至少开启 `download`、`library_query`、`share_video`）。

**复用的原子能力（`cap-*`）**：
- `cap-oss-scout`：给 GitHub 项目列表一键出榜（`tools/oss_scout/build_oss_rank_data.py`），自动串联 `media-scout` 搜 B 站最高播专题、抓 `commits.atom` 更新日期、跑双维透明算分、分流主榜/附页、抓产品图标，并输出 `captae_download_queue.json`；配 `sentence_cut.py` 人声谷点句间精剪；
- `cap-media-scout`：`guohuiyuan/media-scout`（12 站多源素材搜索 + 版权标注）× **`captae` MCP**（`library_query` 查重 → `download` 批量下原片 → `share_video` / `search_cues` / `get_cues` 读口播转写与关键帧精准定切点）；
- `cap-characters`（**形态 D**）：`hunmer/aboutme-pets` 透明 WebP 动态精灵表看板娘（`AboutmePetSprite` / `DafeiyuPet`）；
- `cap-voice-lipsync`：`tools/tts_pipeline.py`（`voice-120` 大肥鱼音色，仅配 OP / 过场 / 结尾 7 段短口播）；
- `cap-bgm-sfx`：`tools/bgm.py`（`go-music-dl` 拉 4 首纯音乐分幕配乐）+ `SfxTrack` 10 声防撞车音效；
- `cap-publish-compliance`：4 比例封面 `OssRankCover` + `+faststart` + **全片零外链域名红线机检**。

---

## 一、核心视觉与音频铁律（一期实战沉淀，必须严格遵守）

1. **严格领域聚焦 + 主榜/附页清晰分流**：
   - 主榜只收**该细分领域强相关**且在 B 站有**单项目专题视频**的开源项目（绝不混入泛工具或合集视频）；
   - B 站暂无专题视频的开源好项目（开源遗珠）与评论区高频提及的闭源标杆，全部放进**片尾附页（不计分）**。
2. **经典彩色周榜视觉体系（杜绝纯白单调 SaaS 卡片）**：
   - **主榜计分页（`RankCardScene`）**：左侧暖奶油全幅底（`#FFF9F0`）+ 巨大 16:9 演示视频窗 + 青/桃/粉胶囊条（纯仓库名 / 语言协议 / `GH更新 YYYY-MM-DD` / `视频 YYYY-MM-DD HH:MM` / 来源标签）+ 真实产品图标 + 双行高信息密度简介；右侧温暖焦糖奶茶底（`#9B7A5A`）+ 挂杆名次盾 + 三星金底总分牌 + **5 组铺满高度的双行倍率块**（每项指标紧贴数字、实时展示 `×10`/`×25`/`×修正A` 等倍率与单维王冠排名）。
   - **OP / 过场 / 结尾 / 封面**：深海青底色（`#0C6F8B`）+ 经典平铺纹理 + 暖奶油色右上角剧透/说明卡片，填满视觉重心。
3. **看板娘「大肥鱼」出镜边界铁律**：
   - 大肥鱼（`DafeiyuPet`）**只出现在 OP、分段过场页（`14—09` / `08—04` / `TOP 3` / `附页`）、结尾复盘页与多比例封面**；
   - **严禁出现在主榜项目计分页（`RankCardScene`）与附页列表（`AppendixPageScene`）**，避免遮挡数据或分散注意力。
4. **零 BGM 叠音铁律**：
   - `buildOssRankTimeline()` 与 `OssRankVideoShell` 强制**跳过所有 `rank_item` 段落的 BGM**；我方 BGM 仅在 OP / 过场 / 附页 / 结尾平滑淡入淡出，播放原版 B 站视频时 100% 保留原片纯净音轨。
5. **周榜节奏 + 绝不半句截断 + 附页充足阅读时长**：
   - 高能演示片段长度对齐周榜阶梯（尾段 ~22s、中段 ~25–26s、TOP 3 ~29–31s），必须经 `tools/oss_scout/sentence_cut.py` 做 `300–3200Hz` 人声谷点停顿对齐；
   - 附页每页驻留 **`18 秒`（`540 帧`）**，每张卡必须带**真实产品图标**，开源遗珠卡必须带 **`GitHub 更新 YYYY-MM-DD`** 绿色胶囊。
6. **全平台零外链红线（小红书一版通发）**：
   - 视频所有画面（主榜胶囊、附页卡片、结尾 TOP 3、封面）及 `publish.md` **严禁出现 `github.com`、`https://`、`bilibili.com` 等外链域名**；统一只展示干净的纯仓库名（如 `ShareX/ShareX`）与 BV 号。

---

## 二、端到端 6 步标准化制作流程

```powershell
# ── 第 0 步：只给 1 个 GitHub 仓库 → 自动找最高播 B 站视频 + 抓全量评论 + 搜同类高星库
python tools/oss_scout/discover_candidates.py `
  --seed-repo <owner/repo> `
  --out-dir work/<topic>
```

> **🛡️ 第 0.5 步（必做）：Agent 兜底补漏与去噪质检（把覆盖率从 ~75% 拉满到 100%）**
> 程序 10 秒跑出初版 `repos.txt` / `comments.json` / `closed_candidates.json` 后，Agent **必须**亲自完成以下 5 项兜底再进入算分：
> 1. **语义通读 `comments.json`**：不只看正则英文词，人工/AI 逐条扫完中文热评，识别中文外号、谐音与隐性需求（例如“晾衣绳 → PicRope”“轻雪 → SnowAir”“有 mac 版吗 → 补 macOS 代表”）；
> 2. **严格领域去噪**：删除非同领域的跨品类干扰（如多合一工具里的其他模块 `Ditto`/`Everything`）以及纯开发库/网页生成器/安卓端；
> 3. **三端与老牌补全**：核对 Windows / macOS / Linux 三端是否都有代表，主动补全未打新 topic 的老牌高星开源项目（如 `Greenshot`/`Ksnip`）与细分场景王牌（如 `Text-Grab`/`NormCap`）；
> 4. **闭源标杆补齐**：整理 3–4 款该领域公认闭源标杆写入 `closed_candidates.json`（不计分、进片尾附页对照）；
> 5. **确认后一键算分**：把最终干净完整的 `repos.txt` 喂给第 1 步 `build_oss_rank_data.py`。

```powershell
# ── 第 1 步：吃兜底后的 repos.txt → 一键拿全套数据（GH更新时间 + media-scout搜B站视频时间与互动 + 双维算分 + 图标 + captae队列）
python tools/oss_scout/build_oss_rank_data.py `
  --repos-file work/<topic>/repos.txt `
  --domain "<领域关键词>" `
  --issue "#02" `
  --subtitle "<细分领域开源替代品专场>" `
  --seed-bvid <种子BV号> `
  --seed-repo <owner/repo> `
  --closed-file work/<topic>/closed_candidates.json `
  --out-dir work/<topic> `
  --icons-dir public/icons/<topic> `
  --icons-prefix icons/<topic> `
  --clips-prefix clips/<topic>
# 自动产出：ranked_data.json（含 updatedAt + bili.pubDate）+ captae_download_queue.json + score_report.md + 全部产品图标！

# ── 第 2 步：确保大肥鱼精灵表与 10 声 SFX 就绪 ────────────────────────────────
python tools/sprite_pack/fetch_aboutme_pets.py --out-dir public/pets
npm run sfx:gen

# ── 第 3 步：Captae MCP 批量下载 & 看片定锚点 + 人声谷点句间停顿精剪 ──────────
# 3a. 读 work/<topic>/captae_download_queue.json，调用 captae MCP：
#     - captae.library_query 查本地是否已有素材
#     - captae.download(url=item.captae_url, resolution="1080p", format="MP4") 批量下载原片并写入 raw_mapping.json
#     - captae.share_video(path=...) 或 captae.subtitle + get_cues 获取带时间戳的转写与关键帧，写入 clip_anchors.json
# 3b. 执行 300–3200Hz 人声谷点句间停顿精剪：
python tools/oss_scout/sentence_cut.py `
  --data work/<topic>/ranked_data.json `
  --raw-map work/<topic>/raw_mapping.json `
  --out-dir public/clips/<topic> `
  --rel-prefix clips/<topic> `
  --anchors work/<topic>/clip_anchors.json

# ── 第 4 步：合成大肥鱼 7 段短口播 + 拉取 4 首纯音乐 BGM ─────────────────────
python tools/tts_pipeline.py `
  --script work/<topic>/dafeiyu_vo.txt `
  --out-dir public/audio/<topic>/vo `
  --timeline work/<topic>/vo_timeline.json `
  --voice voice-120

python tools/bgm.py --query "light instrumental upbeat" --out public/audio/<topic>/bgm/bgm_01_op.mp3

# ── 第 5 步：用 src/core 积木组装工程 & 先出模板图抽帧验收 ───────────────────
# 在 src/videos/<topic>/ 新建入口文件，直接组合 OssRankVideoShell + buildOssRankTimeline + OssRankCover
npm run typecheck
npx remotion bundle src/index.ts --out-dir work/<topic>/bundle --log=error
npx remotion still work/<topic>/bundle <CompId> out/<CompId>/qa/01_origin.png --frame=260
npx remotion still work/<topic>/bundle <CompId> out/<CompId>/qa/02_rank01.png --frame=<RANK1_FRAME>
npx remotion still work/<topic>/bundle <CompId> out/<CompId>/qa/03_appendix.png --frame=<APP1_FRAME>

# ── 第 6 步：渲染 4 比例封面、1080p 成片 + Faststart & 零外链合规机检 ────────
npx remotion still work/<topic>/bundle <CompId>Cover16x9 out/<CompId>/cover-16x9.png
npx remotion still work/<topic>/bundle <CompId>Cover4x3  out/<CompId>/cover-4x3.png
npx remotion still work/<topic>/bundle <CompId>Cover3x4  out/<CompId>/cover-3x4.png
npx remotion still work/<topic>/bundle <CompId>Cover9x16 out/<CompId>/cover-9x16.png

npx remotion render work/<topic>/bundle <CompId> out/<CompId>/<CompId>_raw.mp4 --codec=h264 --crf=20 --audio-codec=aac --audio-bitrate=192k --concurrency=6 --gl=angle
python tools/faststart_pack.py out/<CompId>/<CompId>_raw.mp4 -o out/<CompId>/<CompId>.mp4
python tools/compliance_check.py work/<topic>/dafeiyu_vo.txt out/<CompId>/publish.md --mp4 out/<CompId>/<CompId>.mp4
```

---

## 三、最小 Remotion 组装示例（直接复用 `src/core`）

```tsx
import { registerRoot } from "remotion";
import {
  OssRankRoot,
  buildOssRankTimeline,
  type OssRankDataset,
  type OssRankVoBeat,
} from "../../core";
import rankedRaw from "../../../work/demo/ranked_data.json";
import voRaw from "../../../work/demo/vo_timeline.json";

const DATASET = rankedRaw as OssRankDataset;
const VO_BEATS = (voRaw as { beats: OssRankVoBeat[] }).beats;

export function getEpisodePlan() {
  return buildOssRankTimeline({
    dataset: DATASET,
    voBeats: VO_BEATS,
    bgmFiles: {
      1: "audio/demo/bgm/bgm_01_op.mp3",
      2: "audio/demo/bgm/bgm_02_tier1.mp3",
      3: "audio/demo/bgm/bgm_03_top.mp3",
      4: "audio/demo/bgm/bgm_04_outro.mp3",
    },
    tiers: [
      { id: "14_09", fromRank: 14, toRank: 9, rangeText: "14 — 09", title: "硬核新秀组", subtitle: "...", pet: "dance", accent: "cyan", voBeatIndex: 3, bgmSlot: 2 },
      { id: "08_04", fromRank: 8, toRank: 4, rangeText: "08 — 04", title: "人气黑马对决", subtitle: "...", pet: "conductor", accent: "emerald", voBeatIndex: 4, bgmSlot: 3 },
      { id: "top3", fromRank: 3, toRank: 1, rangeText: "TOP 3", title: "终极殿堂三巨头", subtitle: "...", pet: "cheer", accent: "gold", voBeatIndex: 5, bgmSlot: 3 },
    ],
    appendixVoBeatIndex: 6,
    edVoBeatIndex: 7,
    appendixFramesPerPage: 540, // 18s per appendix page
  });
}

const coverProps = {
  headlineTop: "开源截图工具",
  headlineAccent: "长截图怎么截？",
  subtitle: "滚动截图、标注与文字识别",
  hookPills: [`${DATASET.mainRank.length} 款主榜`, "公开热度"],
  projectTags: DATASET.mainRank.slice(0, 4).map(item => item.name),
};

const plan = getEpisodePlan();
const DemoRoot = () => (
  <OssRankRoot id="DemoOssRank" dataset={DATASET} plan={plan}
    voDir="audio/demo/vo" cover={coverProps} footerText="AI 配音" />
);
registerRoot(DemoRoot);
```

`OssRankRoot` 同时注册 30 fps 主片和四比例封面。`voDir` 使用相对 `public/` 的路径。可选的 `footerText` 会自动避开主榜演示。只需要嵌入主片时可单独使用 `OssRankVideoShell`。

标题、封面和首屏要直接写清工具用途。可在榜单数据中设置 `openingTitle`，如“怎么下载视频、整理素材？”，并用 `mission` 说明具体操作，如“粘贴链接下载视频、搜字幕、剪片段”。未设置 `openingTitle` 时沿用默认观看说明。

主片的 `defaultProps.plan` 就是实际渲染的时间轴。预检和章节导出从 Remotion 的 `getCompositions()` 读取它，避免手写第二份分组、配乐和起止帧。未核实的候选如需保留，可用 `candidate_observation` 单列在不计分附页，写明原因。

## 四、自由混搭提示（Lego 扩展）
- 想把 `vf-oss-rank` 里的 **大肥鱼动态桌宠（`DafeiyuPet`）** 用到 `vf-know` 科普或 `vf-vertical` 竖屏信息图里？直接 `import { DafeiyuPet } from "../../core";` 即可！
- 想把 `cap-oss-scout` 的 **评论区热评挖掘 + 人声谷点精剪** 用到 `vf-essay` 长文吐槽或 `vf-3d` 3D 拆解里？直接调 `tools/oss_scout/bilibili_comments.py` 和 `sentence_cut.py` 即可！
