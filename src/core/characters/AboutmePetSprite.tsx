import React from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import defaultPetsManifest from "../../../public/pets/manifest.json";

export interface AboutmePetMeta {
  pack: string;
  name: string;
  file: string;
  frameWidth: number;
  frameHeight: number;
  columns: number;
  rows: number;
  frameCount: number;
  fps: number;
}

export const ABOUTME_PETS_MANIFEST = defaultPetsManifest as Record<string, AboutmePetMeta>;
export type AboutmePetSlug = keyof typeof defaultPetsManifest;

export interface AboutmePetSpriteProps {
  /** Action slug from manifest (e.g. "wave", "detective", "dance", "cheer", "curtsy") */
  action: AboutmePetSlug | (string & {});
  /** Display width of one frame cell in px (height auto-scales by frameHeight/frameWidth) */
  width?: number;
  /** Optional gentle floating sine bob (disabled automatically when stillFrame is set) */
  bob?: boolean;
  /** Horizontal mirror (aboutme-pets default faces left; flip=true faces right) */
  flip?: boolean;
  /** Playback speed multiplier */
  speed?: number;
  /** Lock to a specific sprite frame index (ideal for <Still> covers!) */
  stillFrame?: number;
  /** Optional custom manifest when using another hunmer/aboutme-pets pack */
  manifest?: Record<string, AboutmePetMeta>;
  style?: React.CSSProperties;
}

/**
 * Deterministic Remotion player for hunmer/aboutme-pets transparent WebP spritesheets
 * (dsh: 8x15 / 120f, dsh1: 8x23 / 180f).
 * Uses <Img> + translate3d inside overflow:hidden so Remotion's delayRender guarantees zero blank frames.
 */
export const AboutmePetSprite: React.FC<AboutmePetSpriteProps> = ({
  action,
  width = 560,
  bob = true,
  flip = false,
  speed = 1.0,
  stillFrame,
  manifest = ABOUTME_PETS_MANIFEST,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps: videoFps } = useVideoConfig();
  const fallback = manifest.wave ?? Object.values(manifest)[0];
  const meta = manifest[action] ?? fallback;

  const cellW = width;
  const cellH = Math.round((width * meta.frameHeight) / meta.frameWidth);

  const spriteIdx =
    typeof stillFrame === "number"
      ? ((Math.floor(stillFrame) % meta.frameCount) + meta.frameCount) % meta.frameCount
      : Math.floor((frame / Math.max(1, videoFps)) * meta.fps * speed) % meta.frameCount;

  const col = spriteIdx % meta.columns;
  const row = Math.floor(spriteIdx / meta.columns);
  const bobY = bob && typeof stillFrame !== "number" ? Math.sin((frame / Math.max(1, videoFps)) * 3.1) * 5 : 0;

  return (
    <div
      style={{
        width: cellW,
        height: cellH,
        overflow: "hidden",
        position: "relative",
        transform: `translateY(${bobY.toFixed(1)}px) scaleX(${flip ? -1 : 1})`,
        filter: "drop-shadow(0 12px 24px rgba(0,0,0,0.28))",
        pointerEvents: "none",
        ...style,
      }}
    >
      <Img
        src={staticFile(meta.file)}
        style={{
          width: cellW * meta.columns,
          height: cellH * meta.rows,
          maxWidth: "none",
          maxHeight: "none",
          position: "absolute",
          left: 0,
          top: 0,
          transform: `translate3d(${-col * cellW}px, ${-row * cellH}px, 0)`,
          imageRendering: "auto",
        }}
      />
    </div>
  );
};

/** Convenience alias for 大肥鱼 (hunmer/aboutme-pets dsh/dsh1 pack) */
export const DafeiyuPet = AboutmePetSprite;
