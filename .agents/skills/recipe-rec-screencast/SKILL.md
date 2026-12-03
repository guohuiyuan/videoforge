---
name: recipe-rec-screencast
description: "视频配方 4（来自 rec2video）：FFmpeg 驱动的录屏成片流水线。录屏体检生成带时间戳联系表 → 广告四处对齐首句机检（标题=口播首句 LCS≥85%）→ 配音反剪画面（拉伸 1.00）→ 点击推镜与合成音效 → 烧字幕 + go-music-dl 自动配乐混音 → HTML 封面与三行标签简介。"
display_name: "配方 04 · FFmpeg 录屏反剪介绍片"
version: 1.0.0
license: AGPL-3.0
tags: [recipe, rec2video, screencast, ffmpeg, hookcheck, github-demo]
---

# 配方 04 · FFmpeg 录屏反剪介绍片（`tools/screencast/`）

适用场景：拿到一段软件/开源项目录屏，快速变成 60–90 秒高完播介绍片（无需写 React/Remotion 代码，也可将反剪产物喂给 Remotion `FloatingVideo3D` 做二次包装）。

## 工具链清单（全部收敛在 `tools/`）
- `tools/screencast/rec2video.py`：主控 CLI（`doctor / new / script / hook / tts / plan / cut / bgm / build / check / cover`）
- `tools/screencast/screencut.py`：带原片绝对时间戳联系表 + 旁白反剪 + 像素坐标推镜换算
- `tools/screencast/hookcheck.py`：四处对齐机检（标题、封面、口播首句、简介首句口径一致，首句与标题 LCS ≥ 85%、数字全落）
- `tools/screencast/render.py`：FFmpeg 画面/推镜/字幕/BGM 混音渲染
- `tools/screencast/cover.py`：Playwright HTML 封面渲染
- 共享底座：`tools/latent_media.py`（配音）、`tools/bgm.py` + `tools/musicdl.py`（BGM 自动搜歌拉取）、`tools/compliance_check.py`（发国内严审平台前核查）

## 标准流水线
```powershell
$R = "tools/screencast/rec2video.py"
python $R doctor
python $R new <录屏.mp4> --repo https://github.com/owner/repo
# 1. 肉眼查看 scan/sheet_*.jpg 找到净区、关键动作秒数与最终成品展示段
# 2. 先定标题，写入 narration.txt 第 1 段（一字不改照念，句首仅加 [笑]）
python $R script <工程>/project.json <工程>/narration.txt --title "<发布标题>"
python $R hook <工程>/project.json
# 3. 配音 → 生成取材骨架 plan.json（>150s 长录屏精剪）→ 反剪 → 渲染
python $R build <工程>/project.json
python $R check <工程>/project.json
python $R cover <工程>/project.json
```

## 与 Remotion 混搭玩法
如果希望把录屏做成 9:16 竖屏深度解析：先跑 `plan` + `cut` 得到纯净无废帧的 `screen-edit.mp4`，直接放入 `FloatingVideo3D`（`src/core/stage/Stage3DPrimitives.tsx`）即可与 3D 像素大肥鱼同框！
