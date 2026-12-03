---
name: cap-latent-media
description: "VideoForge 原子能力 1：统一调用 Latent Audio（165+ 社区音色 TTS + 气声标签）与 Latent Image（文生图 + 公开图库检索）。所有配音与生图脚本的唯一底层入口。"
display_name: "能力 · Latent 配音与生图"
version: 1.0.0
license: AGPL-3.0
tags: [capability, tts, image-generation, latent-media]
---

# cap-latent-media · 统一配音与文生图底座

唯一 CLI：`tools/latent_media.py`（纯 Python 标准库，零 pip 依赖）。密钥统一存放于项目根目录 `keys.env`（已加入 `.gitignore`，模板见 `keys.env.example`）。

## 常用命令

```powershell
# 1. 配置密钥与探活
python tools/latent_media.py keys --audio lat_tk_xxx --image lat_sk_xxx
python tools/latent_media.py doctor
python tools/latent_media.py doctor --no-probe

# 2. 检索音色（需站点 cookie，结果缓存为 voices.json）
python tools/latent_media.py voices -q 大肥鱼
python tools/latent_media.py voices --lang zh --sex Female --limit 15

# 3. 单句配音（支持全角气声标签：[轻笑] [叹气] [惊呼] 等）
python tools/latent_media.py tts --voice voice-120 --text "这期拆解直接上干货。" -o out/line.mp3 --json

# 4. 文生图（并发为 1，steps 8-12，支持 square / portrait / landscape）
python tools/latent_media.py image --prompt "1girl, solo, cel shading, clean lineart" --resolution landscape --steps 10 -o out/scene.png
```

## 关键注意点
- 语音 key 前缀 `lat_tk_`，图像 key 前缀 `lat_sk_`，不可混用。
- 批量口播请优先使用上层流水线 `cap-voice-lipsync`（`tools/tts_pipeline.py`），自动处理并发、重试、静音裁剪、`-16 LUFS` 响度与真实时长帧轴。
- `voice-120`（大肥鱼）遇到 `[笑]`/`[轻笑]` 会产生 ~1 秒前导静音，必须经过静音裁切。
