---
name: recipe-rec-screencast
description: "视频配方 4（OBS 直出高画质精剪，彻底替代 Recordly 慢速导出）：直接剪 OBS 原始 MKV/MP4 录屏，自动启用本机 GPU NVENC/QSV 硬件极速导出；支持 full（1920x1080 满幅极清，贴近 Craft Anything 示例）与 studio（1760x990 预烘焙静态演播室圆角投影，无每帧 CPU gblur）；Lanczos 超采推镜 + 轻量锐化 + 操作聚焦光圈 + -16 LUFS 人声 + 高点击爆款封面与四处对齐标题文案。"
display_name: "配方 04 · OBS 直出高画质精剪介绍片（免 Recordly）"
version: 2.0.0
license: AGPL-3.0
tags: [recipe, obs, screencast, rec2video, nvenc, ffmpeg, hookcheck, github-demo]
---

# 配方 04 · OBS 直出高画质精剪流水线（免 Recordly 导出）

**目标效果**：彻底跳过 Recordly 的龟速重编码，**OBS 录完直接扔进本管线**，自动完成联系表选段、旁白反剪、高清局部推镜 + 聚焦光圈提示、无黑底清晰短字幕、`-16 LUFS` 配音与 BGM 闪避、GPU NVENC 秒级导出与高点击封面/标题文案。

---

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

# 6. GPU NVENC 极速成片（默认 --encoder auto 优先 NVENC -> QSV -> libx264，自动 -16 LUFS + BGM 闪避 + +faststart）
python $R build <工程>/project.json --encoder auto
python $R check <工程>/project.json

# 7. 多比例封面（HTML 模板 viral-github 或 Remotion GitHubShowcaseCover）
python $R cover <工程>/project.json --sizes 16x9,4x3,3x4
```

### `plan.json` 推镜与聚焦光圈示例（操作更清晰）
```json
{
  "shots": [
    {"seg": 2, "off": 1.2, "x": 1480, "y": 420, "z": 1.75, "hold": 1.6, "ring": true, "note": "点击 Start 按钮特写"},
    {"seg": 5, "off": 0.9, "x": 860,  "y": 540, "z": 1.55, "hold": 1.4, "ring": false, "note": "README 核心表格放大"}
  ]
}
```
- **按钮/开关点击**设 `"ring": true`（推镜到位瞬间闪现 0.55 秒亮青色聚焦光圈 + 清脆点击音效）；
- **纯文字/表格特写**设 `"ring": false`，只做锐利放大不挡字。

---

## 四、爆款标题、文案与封面公式（对标《Craft Anything》）

### 1. 四段式强钩子标题（先定标题，口播第 1 句原句照念）
> **`[行业/平台锚点]` + `[领域天花板定位]` + `[硬核增速/体量数字]` + `[项目名 + 一句话硬核定义]`**
> 例：`GitHub届又传来喜讯！AI逆向工程这块最高的山来了！仅11天，狂揽25.8k stars，Craft Anything一款Rust开源重建引擎`

- **小红书短标题**（≤20 字）：`11天2.5万星！开源逆向重建神器实测`
- **抖音短标题**（<30 字）：`仅11天狂揽2.5万星！这款开源重建引擎彻底火了`
- **视频号短标题**（6–16 字）：`11天2.5万星开源重建引擎`

### 2. 高点击封面双路线（全平台合规，不印网址与私域词）
- **路线 A（HTML 秒出）**：`cover.py` 使用内置新模板 `viral-github`（红橙增速胶囊 + 2 行巨字 + 金黄项目标签 + 全宽高清实录界面截图），支持 `16x9` / `4x3` / `3x4` / `9x16`。
- **路线 B（Remotion 可混搭 3D 大肥鱼）**：直接复用 `src/core` 中的 `GitHubShowcaseCover`（传 `kicker` / `headline` / `accentBadge` / `chips` / `screenshot` / `showVoxelMascot`）。

### 3. 发国内严审平台前必跑合规自检
```powershell
python tools/compliance_check.py <工程>/narration.txt --mp4 <工程>/out/<name>.mp4
```
