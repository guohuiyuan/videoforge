import React from "react";
import { Composition, Still } from "remotion";
import { ContrastVoxelCover, type ContrastVoxelCoverProps } from "./core";
import { StarterShowcase } from "./videos/_template/StarterShowcase";

const DEFAULT_COVER_PROPS: Omit<ContrastVoxelCoverProps, "ratio"> = {
  eyebrow: "VideoForge · 可组装代码视频底座",
  titleLine1: "一套共享积木",
  titleLine2: "自由组装五类视频",
  leftCard: { label: "重复造轮子", metric: "5套脚本" },
  rightCard: { label: "VideoForge", metric: "1套底座" },
  steps: [
    { num: "01", text: "统一配音 · -16 LUFS & 口型", shortText: "配音" },
    { num: "02", text: "统一配乐 · BGM & 防撞车 SFX", shortText: "音效" },
    { num: "03", text: "统一角色 · 2D贴图 & 3D像素", shortText: "角色" },
    { num: "04", text: "统一动效 · OneTake & Three.js", shortText: "动效" },
    { num: "05", text: "统一交付 · 多比例封面 & 合规", shortText: "交付" },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="StarterShowcase"
        component={StarterShowcase}
        durationInFrames={270}
        fps={30}
        width={1080}
        height={1920}
      />

      <Still
        id="CoverTemplate16x9"
        component={ContrastVoxelCover}
        width={1920}
        height={1080}
        defaultProps={{ ...DEFAULT_COVER_PROPS, ratio: "16x9" }}
      />
      <Still
        id="CoverTemplate4x3"
        component={ContrastVoxelCover}
        width={1440}
        height={1080}
        defaultProps={{ ...DEFAULT_COVER_PROPS, ratio: "4x3" }}
      />
      <Still
        id="CoverTemplate3x4"
        component={ContrastVoxelCover}
        width={1080}
        height={1440}
        defaultProps={{ ...DEFAULT_COVER_PROPS, ratio: "3x4" }}
      />
      <Still
        id="CoverTemplate9x16"
        component={ContrastVoxelCover}
        width={1080}
        height={1920}
        defaultProps={{ ...DEFAULT_COVER_PROPS, ratio: "9x16" }}
      />
    </>
  );
};
