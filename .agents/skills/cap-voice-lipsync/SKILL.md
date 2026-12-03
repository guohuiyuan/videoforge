---
name: cap-voice-lipsync
description: "VideoForge 原子能力 2：批量合成口播配音、自动裁首尾静音、标准化至 -16 LUFS、按 ffprobe 真实时长生成帧精确 timeline.json，并可选拼接主音轨与导出 30fps RMS 口型包络 lipSync.json（供 Three.js 3D 角色驱动嘴型）。"
display_name: "能力 · 配音时间轴与 30fps 口型同步"
version: 1.0.0
license: AGPL-3.0
tags: [capability, tts, loudnorm, timeline, lip-sync, voice-120]
---

# cap-voice-lipsync · 配音、响度标准化与口型同步流水线

唯一 CLI：`tools/tts_pipeline.py`（依赖 `tools/latent_media.py` 与 `ffmpeg`/`ffprobe`）。

## 硬性铁律
1. **保持原声 1.00x 速度**：严禁对 `voice-120` 使用 `atempo` 强行变速（会导致音色发闷/机械失真）；需要节奏紧凑请把长句拆成短句 beat。
2. **真实时长反推帧数**：所有 Remotion 场景与章节区间必须由 `timeline.json` 的 `start_frame` / `duration_frames` 驱动，禁止估算字数定帧。
3. **统一 `-16 LUFS` 与静音裁切**：自动识别前导静音（`-45dB`）并保留 40ms 呼吸余量，防止开头“空等 1 秒”。

## 一键运行

### 模式 A：逐幕独立 MP3（适用于 `sprite2video` / `know2video`）
```powershell
python tools/tts_pipeline.py `
  --script work/<topic>/script.txt `
  --out-dir public/audio/<topic>/vo `
  --timeline work/<topic>/timeline.json `
  --voice voice-120
```

### 模式 B：主音轨拼接 + 冷开局偏移 + 30fps 口型包络（适用于 `voxel-3d`）
```powershell
python tools/tts_pipeline.py `
  --script work/<topic>/script.txt `
  --out-dir work/<topic>/vo_norm `
  --timeline work/<topic>/timeline.json `
  --voice voice-120 `
  --cold-open-sec 4.2 `
  --stitch public/audio/<topic>/master_vo.mp3 `
  --lip-sync src/videos/<topic>/lipSync.json
```

默认音色登记表维护在 `config/media.json`（主力：`voice-120` 大肥鱼；横屏吐槽：`evil-neuro-cn`）。
