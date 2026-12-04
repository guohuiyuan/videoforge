# AGENTS.md · VideoForge 协作约定

本仓库是所有 AI 代码视频与录屏成片工作的**统一底座与 Skill 武器库**。在这里做任何新视频或新 Skill 时，请严格遵守以下约定：

## 1. 先查底座，禁止重复造轮子
- **配音 / 静音裁切 / `-16 LUFS` / 时间轴 / 30fps 口型包络**：统一调用 `tools/tts_pipeline.py`（底层 `tools/latent_media.py`）。严禁为单个视频手写重复的 TTS 或 `atempo` 变速脚本。
- **BGM / SFX**：BGM 优先用 `public/audio/bgm/` 预设或 `tools/bgm.py`（`go-music-dl`）；SFX 统一用 `public/sfx/` + `SfxTrack`（10 帧防撞车 + 连播降音）。
- **角色组件**：优先从 `src/core` 组合 `CharacterSprite`（2D Q版）、`FullBodyDafeiyu`（2D 全身）或 `VoxelDaFeiYuStudio` / `VoxelDaFeiYuCanvas`（Three.js 3D 像素）。
- **动效数学**：统一从 `src/lib/motion.ts` 导入，不要在单个视频文件里重复定义 `clamp` / `lerp` / `springAt` / `easeOutBack`。

## 2. 双层 Skill 调度规则
- 入口路由：先读 `.agents/skills/videoforge/SKILL.md`。
- 原子能力按需加载：`.agents/skills/cap-*/SKILL.md`。
- 具体视频模板加载：`.agents/skills/vf-*/SKILL.md`（`vf-vertical` 竖屏信息图 / `vf-essay` 横屏方格纸 / `vf-know` 无边框科普 / `vf-rec` 录屏精剪 / `vf-3d` 3D像素叙事，允许跨模板自由混搭）。

## 3. 输出目录与交付底线
- 每个视频的产物必须独立落盘在 `out/<CompId>/`（包含 `<CompId>.mp4`、多比例 `cover-*.png`、`publish.md`、`qa/`）。
- 渲染成片前必先用 `npx remotion still` 抽帧肉眼检查；渲染后必跑 `tools/faststart_pack.py` 与 `tools/compliance_check.py`。
- 严禁提交 `keys.env`、`.env`、`out/` 渲染大视频或 `work/` 临时音频到 Git。
