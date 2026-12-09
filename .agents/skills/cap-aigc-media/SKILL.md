---
name: cap-aigc-media
description: "VideoForge 原子能力 8：统一调用 Sunburst 生图（gpt-image-2.6-sunburst，文生图/垫图 + 自动重试）与 MiniMax-H3 双卡视频生成（CodecOPSD Student /run_video_1，支持多图/动作视频参考迁移与双卡并发分镜调度）。"
display_name: "能力 · AI 生图 (Sunburst) 与双卡视频生成 (MiniMax-H3)"
version: 1.0.0
license: AGPL-3.0
tags: [capability, image-generation, video-generation, sunburst, minimax-h3, motion-transfer]
---

# cap-aigc-media · AI 生图（Sunburst）与双卡视频生成（MiniMax-H3）

统一把外接高质量生图（`gpt-image-2.6-sunburst`）与双卡视频动作迁移（`MiniMax-H3` CodecOPSD Student）沉淀为 VideoForge 共享原子元素，供任意视频配方或 Hypit 复刻工作流直接复用。

两个 CLI 入口（均不硬编码密钥与私密地址）：
1. **生图 CLI**：`tools/sunburst_image.py`（依赖 `httpx` + `Pillow`）
2. **视频生成 CLI**：`tools/minimax_h3.py`（依赖 `gradio_client>=2.0` + `httpx`）

---

## 一、凭据与服务地址配置（本地 `keys.env`，严禁入库）

在仓库根目录 `keys.env`（已 `.gitignore`）或环境变量中配置：

```env
# Sunburst / Narra-Image 生图
NARRA_BASE_URL=https://draw.aliya.moe
NARRA_SESSION_COOKIE=narra_session=your_session_token_here
NARRA_MODEL=gpt-image-2.6-sunburst

# MiniMax-H3 双卡实例地址（私有入口，切勿写进代码或日志）
MINIMAX_H3_A_URL=https://your-h3-a-endpoint/
MINIMAX_H3_B_URL=https://your-h3-b-endpoint/
```

> 说明：`tools/sunburst_image.py` 会按优先级自动回退读取 `../shotcraft/.env`；`tools/minimax_h3.py` 支持通过 `MINIMAX_H3_A_URL` / `MINIMAX_H3_B_URL`、`MINIMAX_H3_ENDPOINTS` 或本地私有文档路径 `MINIMAX_H3_DOC` 自动解析，且**默认不打印真实地址，仅输出 `H3-A` / `H3-B` 逻辑标签**（适合录屏与安全共享）。

---

## 二、常用命令

### 1. 环境与服务探活

```powershell
# 检查 Sunburst 登录态与余额
python tools/sunburst_image.py doctor

# 检查 gradio_client 版本（Gradio 6 需 >=2.0）及 H3-A / H3-B 双卡存活
python tools/minimax_h3.py doctor
```

### 2. Sunburst 生图（`gpt-image-2.6-sunburst`）

```powershell
# 文生图（支持 9:16 / 16:9 / 1:1）
python tools/sunburst_image.py generate `
  --prompt "Pale blue-grey pleated vertical fabric curtains hanging indoors under soft daylight, clean 2D anime background illustration" `
  --aspect-ratio 9:16 `
  -o work/<topic>/assets/bg.png --json

# 垫图生图（支持多张 --ref，自动转 PNG 并对 429 / 审核抖动自动重试；可加 --fallback-t2i）
python tools/sunburst_image.py generate `
  --prompt "Keep the exact character from the reference image, front close-up portrait smiling warmly at camera" `
  --ref assets/char/hero.png `
  --aspect-ratio 9:16 `
  --retries 4 --fallback-t2i `
  -o work/<topic>/assets/hero_selfie.png --json

# 批量生图（JSON 数组：[{id, prompt, references?, aspect_ratio?, model?}]）
python tools/sunburst_image.py batch `
  --spec work/<topic>/image_shots.json `
  --out-dir work/<topic>/assets/images `
  --skip-existing
```

### 3. MiniMax-H3 双卡视频生成与动作迁移

```powershell
# 单镜头生成（默认 Student /run_video_1，竖屏 832 x 480，24fps）
python tools/minimax_h3.py generate `
  --prompt "2D anime animation. The character in <Picture 1> speaks enthusiastically straight to camera, following the expressions and head movement of <Video 1>." `
  --ref work/<topic>/assets/hero_selfie.png `
  --ref work/<topic>/assets/motion_01.mp4 `
  --size "832 x 480" --frames 124 --seed 202601 `
  -o work/<topic>/assets/h3_shots/shot_01.mp4 --json

# 双卡并行批量生成（自动将分镜交替分配至 H3-A / H3-B 两条串行队列，严格遵守每卡并发=1）
python tools/minimax_h3.py batch `
  --spec work/<topic>/h3_shots.json `
  --out-dir work/<topic>/assets/h3_shots `
  --skip-existing
```

`h3_shots.json` 最小示例：

```json
[
  {
    "id": "shot_01",
    "frames": 124,
    "size": "832 x 480",
    "seed": 202601,
    "references": ["work/demo/hero.png", "work/demo/motion_01.mp4"],
    "prompt": "The character in <Picture 1> speaks toward the camera following the movement of <Video 1>."
  },
  {
    "id": "shot_02",
    "frames": 90,
    "size": "832 x 480",
    "seed": 202602,
    "references": ["work/demo/hero.png", "work/demo/motion_02.mp4"],
    "prompt": "The character in <Picture 1> nods firmly and smiles following <Video 1>."
  }
]
```

---

## 三、实战避坑铁律

1. **画幅方向别写反（`height x width`）**：MiniMax-H3 的 `size` 参数是**高 × 宽**，竖屏 9:16 必须传 `"832 x 480"`（或 `"736 x 416"`），横屏 16:9 才传 `"480 x 832"`。
2. **帧数必须满足 `17n + 5`**：仅支持整数 `56`（2.33s）/ `73`（3.04s）/ `90`（3.75s）/ `124`（5.17s）/ `158`（6.58s）/ `243`（10.13s）/ `362`（15.08s），均按 24 fps 输出；配音后按真实时长把台词分段对齐到最接近的帧档位。
3. **强制使用 Student 加速接口 & 单卡串行**：生产默认走 `/run_video_1`（CodecOPSD Student），严禁向同一张卡并发提交多条请求；统一使用 `batch` 子命令自动交替分发到 `H3-A` 和 `H3-B` 实现 2x 吞吐。
4. **`gradio_client` 版本要求**：服务端为 Gradio 6（`/gradio_api` 前缀），旧版 `gradio_client 1.3.x` 会报 `/info` 404，必须保持 `gradio_client >= 2.0`。
5. **Sunburst 参数与高保真角色策略**：`draw.aliya.moe` 的 `aspectRatio` 仅接受 `9:16` / `16:9` / `1:1`（不要传 `3:4`）；当图生图审核接口出现间歇抖动或需要 100% 锁定官方人设（如 `ai-chan-sheets` 大肥鱼）时，优先用 `gpt-image-2.6-sunburst` 文生图生成纯净场景背景，再与超清无损角色原图合成为基准图送入 MiniMax-H3。
6. **动作参考视频先去水印/贴纸**：将原视频片段作为 `<Video 1>` 送入 MiniMax-H3 前，先用 `ffmpeg delogo` 清除原片平台水印与浮动贴纸，避免模型把残影带入生成画面。
