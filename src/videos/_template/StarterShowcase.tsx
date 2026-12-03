import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  CleanSubtitle,
  MacWindow3D,
  SfxTrack,
  TopPixelRunnerBar,
  VoxelDaFeiYuStudio,
  type SfxCue,
} from "../../core";
import { fadeUp } from "../../lib/motion";
import type { ProportionalChapter, SubtitleCue } from "../../types/video";

const DEMO_CHAPTERS: ProportionalChapter[] = [
  { id: "intro", label: "组装底座", startFrame: 0, endFrame: 90, durationFrames: 90 },
  { id: "mix", label: "自由混搭", startFrame: 90, endFrame: 180, durationFrames: 90 },
  { id: "ship", label: "一键交付", startFrame: 180, endFrame: 270, durationFrames: 90 },
];

const DEMO_SUBS: SubtitleCue[] = [
  { startFrame: 6, endFrame: 84, text: "一套 VideoForge 底座，搞定五类 AI 代码视频" },
  { startFrame: 96, endFrame: 174, text: "2D 贴图、无边框运镜、3D 像素角色自由混搭" },
  { startFrame: 186, endFrame: 264, text: "统一配音、音效、封面与合规自检，不再重复造轮子" },
];

const DEMO_SFX: SfxCue[] = [
  { frame: 4, sound: "pop" },
  { frame: 90, sound: "whoosh" },
  { frame: 180, sound: "chime" },
];

/**
 * Starter Showcase demonstrating VideoForge composable Lego blocks:
 * 3D Voxel Studio + Top Safe-Zone Proportional Pixel Runner + 3D Mac Window + Outlined Subtitle + Anti-Collision SFX
 */
export const StarterShowcase: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const card = fadeUp(t, 0.2, 0.45, 36);

  return (
    <AbsoluteFill>
      <VoxelDaFeiYuStudio
        pose={frame < 90 ? "wave" : frame < 180 ? "explain" : "celebrate"}
        globalFrame={frame}
        theme={frame < 90 ? "lavender" : frame < 180 ? "sky" : "mint"}
        floatProp={frame < 90 ? "question" : frame < 180 ? "bulb" : "star"}
        anchorY={-0.65}
      />

      <div
        style={{
          position: "absolute",
          top: 260,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          opacity: card.opacity,
          transform: `translateY(${card.y}px) scale(${card.scale})`,
          zIndex: 25,
        }}
      >
        <MacWindow3D title="videoforge · composable-recipe.tsx" width={880} dark>
          <div style={{ padding: "26px 30px", color: "#E2E8F0", fontSize: 28, lineHeight: 1.65 }}>
            <div>• Stage: DynamicBackground / OneTakeGround / EditorialSurface</div>
            <div>• Character: 2D Chibi / 2D Fullbody / 3D Three.js Voxel</div>
            <div>• Audio: -16 LUFS TTS + LipSync + Auto BGM + 10-SFX Track</div>
          </div>
        </MacWindow3D>
      </div>

      <TopPixelRunnerBar chapters={DEMO_CHAPTERS} globalFrame={frame} lightSurface />
      <CleanSubtitle subtitles={DEMO_SUBS} globalFrame={frame} />
      <SfxTrack cues={DEMO_SFX} />
    </AbsoluteFill>
  );
};
