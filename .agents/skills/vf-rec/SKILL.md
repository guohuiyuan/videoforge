---
name: vf-rec
description: "模板 4「录屏精剪」（原 recipe-rec-screencast）：直接剪 OBS / Recordly 录屏，GPU NVENC/QSV 极速导出 1080p 介绍片；支持 full 满幅极清与 studio 圆角阴影演播室、旁白反剪、点击推镜聚焦、接入 public/sfx 10声防撞车自动节奏音效、-16 LUFS 人声与 go-music-dl 低音量配乐（禁用人声退避抽吸），默认输出经典白底仓库页风（repo-page）多比例封面与四处对齐标题文案。"
display_name: "04 · 录屏精剪"
version: 2.6.0
license: AGPL-3.0
tags: [vf-template, 录屏精剪, 模板4, 录屏介绍片, obs, recordly, screencast, rec2video, nvenc, ffmpeg]
---

# 04 · 录屏精剪（`vf-rec` · `1920×1080`, GPU 极速直出）

**目标效果**：彻底跳过 Recordly 的龟速重编码，**OBS 录完直接扔进本管线**，自动完成联系表选段、旁白反剪、高清局部推镜 + 聚焦光圈提示、无黑底清晰短字幕、**`public/sfx/` 10 声防撞车自动节奏音效**、`-16 LUFS` 配音与**恒定低音量平稳 BGM（严禁开启人声退避/闪避）**、GPU NVENC 秒级导出与高点击封面/标题文案。

---

## 每次执行与交付

新建视频、换配乐、更新数据和重新剪辑均执行本节。仅请求单个素材或预览时按用户指定范围交付。

1. 先读 [配乐与音效](../cap-bgm-sfx/SKILL.md)。录屏项目默认通过 VideoForge 接入 **go-music-dl**，用实际取得的音轨混音。先检查已有工程的来源记录和音频文件，来源与哈希一致时可复用。仅匹配歌名、查询曲库或发现旧的 `assets/bgm.mp3` 都不算接入成功。禁止静默改用内置预设、同名文件或干声。用户指定曲目、提供音频或明确要求关闭配乐时按其要求执行。
2. 标题、简介、话题和四张封面随成片一起准备，无需等用户再要。用同一份数据核对口播、字幕、图表、封面文案、标题和简介。特别检查版本、时间、名次、单位和样本数。更新视频时清理过时说法，保留用户指定的措辞与排除项。
3. `out/<name>/publish.md` 用一级标题写发布标题，空一行后写可直接发布的简介，再单独一行写 #话题。主标题须与工程 title 一致，需要追加平台后缀时用全角竖线分隔。章节、资料、内部备注放在话题之后的二级标题下。不要把占位内容交付给用户。
4. 正式 `build` 会执行交付检查。用其他工具混音、渲染、更新成片时，对对应的工程再执行 `check`。需要先抽帧制作封面时用 `build --render-only`，将最终成片和字幕放入交付目录，完成封面与发布文案后执行 `check`。预览、中间视频或仅有 MP4 不能当作完整交付。
5. 检查非零退出就修复并重跑。检查通过后，打开四种比例的封面检查裁切和溢出，试听最终成片的开头、转场及结尾，确认音乐和旁白都能听清。程序检查音乐源前 3 秒，最终混音和跨素材的语义一致性仍须人工核对。
6. **最终回复直接给出可点击的成片、完整标题、可见的横版封面预览、四种比例封面链接、可复制的简介与话题。** 使用检查输出的本期内容，并注明所用 BGM。不能仅回复目录、压缩包或完成状态。若用户指定了不同的交付范围或回复格式，遵从用户本次要求。

## 一、OBS 最佳录制参数（一次配好，画质直接拉满）

按以下设置录制后，放大 1.6x–2.0x 看按钮和代码依然**刀锋般锐利**：
1. **格式**：`MKV`（断电不损坏，`rec2video.py` 原生直读，无需手动转码）或 `MP4`。
2. **分辨率 & 帧率**：优先显示器原生 **2560×1440（2K）或 1920×1080 @ 60fps**（有 2K 源在 1080p 推镜 1.6x 时等于零损原生画质！）。
3. **编码器**：`NVIDIA NVENC H.264`（或 `QuickSync H.264`），码率控制 **`CQP = 16`**（画质几乎无损，文件不大且几乎不占 CPU）。
4. **界面清晰度技巧**：
   - 浏览器页面按 `Ctrl +` 放大到 **125%–150%** 再录 GitHub README / 文档，文字在手机竖屏看也一清二楚；
   - 浏览器 `F11` 全屏或裁掉顶部地址栏与 Windows 任务栏（`crop` 一步裁净）；
   - 每个关键按钮/面板点击前后各**停顿 1.5–2 秒**，方便反剪与精准推镜聚焦。

---

## 二、两种画面模式自由切换（告别旧版缩成小框 + 卡顿模糊）

| 模式（`--layout`） | 画幅占比 | 视觉风格 | 适用场景 | 导出速度 |
|---|---:|---|---|---|
| **`full`（新默认）** | **100%**（`1920×1080`） | 贴近《Craft Anything》示例：满幅极清画面 + Lanczos 超采局部推镜 + 轻量 `unsharp` 锐化 + 亮青色操作聚焦光圈 | GitHub README 拆解、软件实操演示、代码/面板细节多 | **极快**（纯 yuv420p 直通 NVENC，60s 成片约 6–10 秒） |
| **`studio`** | **92%**（`1760×990`） | 替代 Recordly 桌面演播室风：深蓝渐变底 + 18px 圆角 + **预烘焙 1 帧静态投影 PNG**（零每帧 CPU `gblur`！） | 需要精致留白高级感的软件发布会/官网展示 | **很快**（比旧版快 8–10 倍） |

---

## 三、端到端操作命令（全部工具已统一至 `tools/`）

```powershell
$R = "tools/screencast/rec2video.py"

# 1. 体检环境（ffmpeg / latent_media.py / BGM / playwright）
python $R doctor

# 2. 直接吃 OBS 录屏（默认 full 满幅模式；需要 Recordly 圆角阴影改 --layout studio）
python $R new "C:\Videos\obs-2026-demo.mkv" --repo https://github.com/owner/repo --layout full

# 3. 肉眼查看 scan/sheet_*.jpg，记下：净区 crop、每段起止秒数、重点点击坐标 (x,y) 与最终成品展示段
# 4. 先定标题，将标题原文抄入 narration.txt 第 1 段（句首加 [笑]），每段 12–16 字短句
python $R script <工程>/project.json <工程>/narration.txt --title "<爆款发布标题>"
python $R hook <工程>/project.json

# 5. 长录屏精剪：生成 plan.json 填入 segments 与 shots（每条 shot 默认 ring=true 自动打亮青聚焦光圈）
python $R tts <工程>/project.json
python $R plan <工程>/project.json
python $R cut <工程>/project.json

# 6. 在 <工程>/out/<name>/publish.md 写入标题、简介和话题。
# 6a. 从接入用户曲库的 go-music-dl 选曲。$env:MUSIC_BASE 为实际服务地址，含 /music。
# 先试听并确认使用权限。$trackId 取自下方 tracks 的 id，曲库较大时按 has_more 翻页。
if (-not $env:MUSIC_BASE) { throw "先连接 go-music-dl 本地曲库并设置 MUSIC_BASE" }
$base = $env:MUSIC_BASE.TrimEnd('/')
(Invoke-RestMethod "$base/local_music?offset=0&limit=50").tracks | Select-Object id,name,artist,duration,source
# 将 <曲目ID> 换成选中的本地条目，禁止省略 --source local
$trackId = "<曲目ID>"
python $R bgm <工程>/project.json --base $base --no-local --source local --pick $trackId --volume 0.10
if ($LASTEXITCODE -ne 0) { throw "go-music-dl 音轨未导入，请检查曲库和曲目 ID" }
Get-FileHash <工程>/assets/bgm.mp3 -Algorithm SHA256

# 6b. 检查或创建 cover/spec.json，核对模板、文案和截图后用 VideoForge 出图。
python $R cover <工程>/project.json --sizes 16x9,4x3,3x4,9x16
if ($LASTEXITCODE -ne 0) { throw "封面生成失败" }

# 7. 正式渲染并检查。手动更新素材后可独立复查。
python $R build <工程>/project.json --encoder auto
if ($LASTEXITCODE -ne 0) { throw "请修复上面的交付问题" }
python $R check <工程>/project.json
if ($LASTEXITCODE -ne 0) { throw "交付检查未通过" }
```

### `plan.json` 关键对话停顿、推镜与聚焦光圈示例（操作与阅读都更清晰）
```json
{
  "segments": [
    {"at": 5.8, "pause_at": 1.0, "max": 6.0, "note": "滚入关键 AI 对话后静止停顿，方便观众读完"},
    {"at": 10.5, "freeze": true, "max": 4.5, "note": "直接定格关键结论卡片"},
    {"at": 11.4, "pause_at": 1.1, "pause_dur": 2.8, "max": 6.5, "note": "弹出预览后停 2.8 秒再继续"}
  ],
  "shots": [
    {"seg": 2, "off": 1.2, "x": 1480, "y": 420, "z": 1.75, "hold": 1.6, "ring": true, "note": "点击 Start 按钮特写"},
    {"seg": 5, "off": 0.9, "x": 860,  "y": 540, "z": 1.55, "hold": 1.4, "ring": false, "note": "README 核心表格放大"}
  ]
}
```
- **关键对话 / 代码 / 终端结论段必须停顿（严禁一直滚动）**：
  - 展示 AI 对话记录（Codex / Claude / Chat）、长 README、配置清单或排查结论时，**不要让录屏一直匀速滚动**，否则观众根本来不及读字；
  - `screencut.py` 原生支持分段定格：在 `plan.json` 的 `segments` 条目中加 **`"pause_at": 1.0`**（先滚 1.0 秒入位，随后自动克隆定格至该段结束）、**`"freeze": true`**（直接定格 `at` 处的静止帧整段），或 **`"pause_at"` + `"pause_dur"`**（滚到位后定格停顿指定秒数再继续播放），再配合 `shots` 平滑推镜特写，给观众 2.5–4 秒从容阅读关键文字。
- **手机真机竖屏实录严禁推镜裁切关键信息**：
  - 混剪 iPhone / Android 真机竖屏录屏时，优先合成为 16:9 演播室完整机身画中画，并**避免在手机实录段叠加大幅推镜**，完整保留状态栏、系统授权弹窗及「关于本机 / 桌面点开 App → 真实运行」的一镜到底证据链；涉及个人账号/序列号时做时段限定局部脱敏，仅保留必要证明信息（如机型 `iPhone 14`）。
- **按钮/开关点击**设 `"ring": true`（推镜到位瞬间闪现 0.55 秒亮青色聚焦光圈 + 清脆 `click` 音效）；
- **纯文字/表格特写**设 `"ring": false`，只做锐利放大不挡字，配轻柔 `whoosh`。

### 配乐来源与复核

- 以上命令使用已连接的 go-music-dl 本地曲库。未配置 `MUSIC_BASE` 时，先用 `python tools/musicdl.py status` 检查实例，再核对 `/local_music` 返回的 `download_dir` 和曲目。若服务未连通、曲库为空或导入失败，先排查服务和路径。仍无法取得可用音轨时说明缺项，保留已完成的剪辑，勿将自动补曲的版本标为交付版。曲库可访问不代表取得公开发行授权。
- 用户直接提供可用配乐时用 `python $R bgm <工程>/project.json --file "<音频路径>" --volume 0.10`。用户明确不要配乐时用 `python $R bgm <工程>/project.json --off`。两种情况均跳过 6a。
- 在工程内记录曲名、作者、来源、曲目 ID、导入文件的 SHA-256 和实际剪用区间。确认 `project.json` 的 `bgm.src` 指向导入文件，渲染前复核哈希。若另行混音，须从该文件制作音乐轨。换曲后重混并更新成片、发布文案中的署名和已有发布包，试听最终 MP4 的片头、转场和片尾。

### BGM 混音铁律（禁用人声退避 / 闪避）
- **严禁开启 `duck: true`（`sidechaincompress` 动态人声闪避）**：旁白句间停顿时压限器快速释放会导致音乐「一下高一下低」的抽吸感，听感极难受。
- **默认配置**：`bgm` 固定使用 `"duck": false`、`"volume": 0.10`（区间 `0.09–0.12`，仅保留开头 `1.5s` 淡入与结尾 `2.2s` 淡出），让 `-16 LUFS` 人声清晰透亮、背景音乐全程平稳顺滑。
- 若片尾有纯画面无旁白展示高潮（例如电影对比段），可通过分段预塑形缓坡拉高音量，依然禁止使用动态侧链退避。

### 音效系统（直连 `cap-bgm-sfx` 10 声库 + 10 帧防撞车）
渲染时自动读取 `public/sfx/` 的 10 种标准短音效（`whoosh` / `pop` / `ding` / `sparkle` / `tick` / `stamp` / `thud` / `mallet` / `click` / `chime`，若缺失先跑 `npm run sfx:gen`），内置与 Remotion `SfxTrack` 一致的**防撞车规则**（默认最小间隔 `0.35s`，同类连播自动 `×0.65` 降音，软限幅防爆音）：

1. **自动节奏音效（`sfx.auto: true`，默认开启）**：
   - **开场钩子**：`0.06s` 自动打一记清脆 `pop`；
   - **跨场景大跳剪**（自动比对 `plan.json` 相邻两段原片时间差 `≥ 2.0s`）：提前 `0.14s` 对齐切点打轻柔 `whoosh`；
   - **推镜 / 点击焦点**：`ring: true` 打 `click`，`ring: false` 打轻柔 `whoosh`；
   - **最终成果揭晓 & 片尾收官**：末段大跳剪切入成果页自动打 `sparkle`，结尾前 `1.05s` 柔和落 `chime`。
2. **手动精编 `sfx.cues`（支持秒数 `at` 或段落锚点 `seg + off`，优先级高于自动音效）**：
```json
"sfx": {
  "enabled": true,
  "auto": true,
  "gain": 0.72,
  "min_gap": 0.35,
  "repeat_scale": 0.65,
  "cues": [
    {"seg": 11, "off": 1.6, "sfx": "ding", "vol": 0.85, "note": "上传成功弹窗提示"},
    {"seg": 12, "off": 0.1, "sfx": "sparkle", "vol": 0.85, "note": "浏览器秒开高清原图"}
  ]
}
```
> 实际排程结果会同步落盘到 `<工程>/work/sfx-cues.json`，方便随时检查每声落点；如需纯人声不加音效设 `"enabled": false`。

---

## 四、爆款标题、文案与封面公式（对标《Craft Anything》）

### 1. 四段式强钩子标题（先定标题，口播第 1 句原句照念）
> **`[行业/平台锚点]` + `[领域天花板定位]` + `[硬核增速/体量数字]` + `[项目名 + 一句话硬核定义]`**
> 例：`GitHub届又传来喜讯！AI逆向工程这块最高的山来了！仅11天，狂揽25.8k stars，Craft Anything一款Rust开源重建引擎`

- **小红书短标题**（≤20 字）：`11天2.5万星！开源逆向重建神器实测`
- **抖音短标题**（<30 字）：`仅11天狂揽2.5万星！这款开源重建引擎彻底火了`
- **视频号短标题**（6–16 字）：`11天2.5万星开源重建引擎`

### 2. 高点击封面路线（默认经典白底 `repo-page`，全平台合规不印网址与私域词）
- **统一使用 VideoForge 出图**。新建、重剪、外部合成及单独换封面都走 `rec2video.py cover`。在 `cover/spec.json` 明确设置 `"template": "repo-page"` 和 `"theme": "light"`。旧工程也要检查这两个字段。除非用户明确指定其他样式，不另写模板或用视频首帧替代封面。
- **逐幅验收**。打开 `out/<name>/cover-{16x9,4x3,3x4,9x16}.png`。检查标题、徽章、人物和演示重点有无裁切。横向多栏对比在竖版可只留关键两栏，用 `--spec <竖版配置> --sizes 3x4,9x16` 单独重出。同步已有图文首卡、封面预览和发布包，再核对文件。
- **默认路线（经典白底仓库页 `repo-page`）**：`cover.py` 默认模板 `repo-page`（`theme: "light"`）：
  - **版式**：顶部导航（`阅读` / `贡献` / `更新日志` / `安全性`）+ 宽字距大写英文项目名 + **满幅圆形官方图标**（若原图标自带透明圆角边距，需内缩裁成满幅正方形后再入圆形框，杜绝白边）+ 中文大字主标题（6–8 字）+ 双行加粗卖点 + 5 枚胶囊徽章（主语言 / 全平台 / 核心数字 / 开源协议 / `xx.xk Stars`）+ 底部出血高清产品实录截图（优先选顶部元素饱满的页面，确保 16:9 露出区有内容）。
  - 支持 `16x9` / `4x3` / `3x4` / `9x16` 四规格一键出图。
- **备选深色路线**：仅在用户明确要求深色高对比视觉风时，切用 `viral-github` 模板或 Remotion `GitHubShowcaseCover`。

### 3. 兼容已有 Recordly 录屏的剪辑注意点
- 若输入源本身是 Recordly 导出的成片（已自带光标放大、点击波纹与平滑推镜）：
  - 使用 `--layout full`，并通过 `crop` 精准裁掉浏览器顶部标签栏、书签栏与地址栏；
  - `plan.json` 里的 `shots` 仅补在**原片未推镜的广角静态段**，倍率控制在 `1.30–1.35` 且设 `"ring": false`，避免与 Recordly 原生推镜/点击圈双重叠加；
  - 联系表选段时主动剔除赞助商区域、收款二维码以及地址栏误粘贴/搜索空转片段。

### 4. 发国内严审平台前必跑合规自检
```powershell
python tools/compliance_check.py <工程>/narration.txt --mp4 <工程>/out/<name>.mp4
```
