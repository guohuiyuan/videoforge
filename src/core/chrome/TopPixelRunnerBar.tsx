import React from "react";
import { useVideoConfig } from "remotion";
import type { ProportionalChapter } from "../../types/video";
import { clamp01, lerp } from "../../lib/motion";

export const FONT_SANS =
  '"HarmonyOS Sans SC", "MiSans", "PingFang SC", "Microsoft YaHei UI", "Noto Sans SC", sans-serif';
export const FONT_MONO = '"JetBrains Mono", "Cascadia Code", Consolas, monospace';

/**
 * Pure Pixel-Art Running Mini DaFeiYu (exact palette match to our 3D Voxel DaFeiYu!)
 * 2-phase articulated running legs + wagging whale tail + blue hair + white maid headband
 */
const PixelRunningDaFeiYu: React.FC<{ stepAlt: boolean }> = ({ stepAlt }) => (
  <svg
    width={48}
    height={48}
    viewBox="0 0 16 16"
    shapeRendering="crispEdges"
    style={{
      display: "block",
      filter: "drop-shadow(0 2px 5px rgba(0,0,0,0.45))",
    }}
  >
    {/* Ahoge */}
    <rect x={6} y={0} width={2} height={1} fill="#1D4ED8" />
    <rect x={8} y={0} width={1} height={1} fill="#60A5FA" />
    {/* White maid headband */}
    <rect x={5} y={1} width={6} height={1} fill="#FFFFFF" />
    {/* Hair top & flowing back hair */}
    <rect x={4} y={2} width={8} height={2} fill="#3B82F6" />
    <rect x={2} y={4} width={4} height={4} fill="#2563EB" />
    <rect x={1} y={6} width={2} height={2} fill="#60A5FA" />
    {/* Whale fin ear */}
    <rect x={4} y={3} width={2} height={1} fill="#1E2A4A" />
    {/* Face & blue eye + blush */}
    <rect x={6} y={4} width={5} height={3} fill="#FFE5D9" />
    <rect x={9} y={5} width={1} height={1} fill="#172554" />
    <rect x={8} y={6} width={1} height={1} fill="#FCA5A5" />
    {/* Maid navy bodice & white apron */}
    <rect x={5} y={7} width={5} height={4} fill="#1B2340" />
    <rect x={7} y={8} width={3} height={3} fill="#F8FAFC" />
    {/* Running whale tail wagging behind */}
    <rect x={2} y={stepAlt ? 9 : 10} width={3} height={2} fill="#1E2A4A" />
    <rect x={0} y={stepAlt ? 8 : 9} width={2} height={2} fill="#26335C" />
    {/* Skirt white frill */}
    <rect x={4} y={11} width={7} height={1} fill="#FFFFFF" />
    {/* Articulated 2-frame running legs & navy shoes */}
    {stepAlt ? (
      <>
        <rect x={5} y={12} width={2} height={2} fill="#FFE5D9" />
        <rect x={4} y={14} width={2} height={2} fill="#1E294B" />
        <rect x={9} y={12} width={2} height={2} fill="#FFE5D9" />
        <rect x={10} y={13} width={2} height={2} fill="#1E294B" />
      </>
    ) : (
      <>
        <rect x={6} y={12} width={2} height={2} fill="#FFE5D9" />
        <rect x={6} y={14} width={2} height={2} fill="#1E294B" />
        <rect x={8} y={12} width={2} height={2} fill="#FFE5D9" />
        <rect x={8} y={14} width={2} height={2} fill="#1E294B" />
      </>
    )}
  </svg>
);

export interface TopPixelRunnerBarProps {
  chapters: ProportionalChapter[];
  globalFrame: number;
  lightSurface: boolean;
}

/**
 * Duration-Proportional Chapter Rail fixed strictly below Bilibili 9:16 top safe zone (Y: 152px)
 * Inspired by know2video's RunnerChapterBar, upgraded to 100% pure Pixel DaFeiYu
 */
export const TopPixelRunnerBar: React.FC<TopPixelRunnerBarProps> = ({
  chapters,
  globalFrame,
  lightSurface,
}) => {
  const { fps, width } = useVideoConfig();
  const t = globalFrame / fps;

  const sidePad = 48;
  const segGap = 8;
  const trackW = width - sidePad * 2;
  const totalFrames = Math.max(
    1,
    chapters.reduce((sum, ch) => sum + Math.max(1, ch.durationFrames), 0)
  );
  const barsW = Math.max(1, trackW - Math.max(0, chapters.length - 1) * segGap);

  let playheadX = trackW;
  let accum = 0;
  let found = false;
  for (let i = 0; i < chapters.length; i++) {
    const ch = chapters[i];
    const end = ch.startFrame + ch.durationFrames;
    if (globalFrame < end) {
      const localFrac = clamp01((globalFrame - ch.startFrame) / Math.max(1, ch.durationFrames));
      playheadX = i * segGap + ((accum + localFrac * ch.durationFrames) / totalFrames) * barsW;
      found = true;
      break;
    }
    accum += ch.durationFrames;
  }
  if (!found && globalFrame <= 0) playheadX = 0;
  playheadX = Math.max(18, Math.min(trackW - 18, playheadX));

  // Energetic pixel stride cycle (~3.4 steps/sec)
  const strideHz = 3.4;
  const phase = t * Math.PI * 2 * strideHz;
  const hopUnit = Math.abs(Math.sin(phase));
  const hopY = -hopUnit * 8;
  const tiltDeg = 3.5 + Math.sin(phase) * 4.5;
  const scaleX = lerp(1.06, 0.96, hopUnit);
  const scaleY = lerp(0.94, 1.05, hopUnit);
  const stepAlt = Math.floor(t * strideHz * 2) % 2 === 0;

  // Pixel square dust puffs
  const puffs = [0, 0.34, 0.67].map((off, idx) => {
    const p = (t * strideHz + off) % 1;
    return {
      key: idx,
      dx: -20 - p * 30,
      dy: -4 - Math.sin(p * Math.PI) * 10 - p * 4,
      size: 6 + Math.round(p * 4),
      opacity: (1 - p) * (p < 0.15 ? p / 0.15 : 1) * (lightSurface ? 0.45 : 0.65),
    };
  });

  const activeGradient = lightSurface
    ? "linear-gradient(90deg, #2563EB 0%, #0EA5E9 100%)"
    : "linear-gradient(90deg, #38BDF8 0%, #FBBF24 100%)";
  const doneGradient = lightSurface
    ? "rgba(37, 99, 235, 0.55)"
    : "rgba(56, 189, 248, 0.55)";
  const trackBg = lightSurface ? "rgba(15, 23, 42, 0.14)" : "rgba(255, 255, 255, 0.22)";
  const sparkColor = lightSurface ? "#2563EB" : "#FBBF24";

  return (
    <div
      style={{
        position: "absolute",
        top: 152,
        left: sidePad,
        right: sidePad,
        fontFamily: FONT_SANS,
        pointerEvents: "none",
        zIndex: 60,
      }}
    >
      {/* Subtle scrim pill behind rail when over busy footage */}
      <div
        style={{
          position: "relative",
          padding: "36px 14px 10px 14px",
          borderRadius: 20,
          backgroundColor: lightSurface ? "rgba(248, 248, 246, 0.78)" : "rgba(8, 10, 18, 0.58)",
          backdropFilter: "blur(10px)",
          border: lightSurface
            ? "1px solid rgba(15, 23, 42, 0.08)"
            : "1px solid rgba(255, 255, 255, 0.12)",
        }}
      >
        {/* Rail + Pixel Running DaFeiYu */}
        <div style={{ position: "relative", height: 8, width: "100%" }}>
          {/* Pixel dust squares */}
          {puffs.map((pf) => (
            <div
              key={pf.key}
              style={{
                position: "absolute",
                left: Math.max(0, playheadX * ((trackW - 28) / trackW) + pf.dx),
                top: pf.dy,
                width: pf.size,
                height: pf.size,
                backgroundColor: sparkColor,
                opacity: pf.opacity,
              }}
            />
          ))}

          {/* Glowing playhead pixel bead */}
          <div
            style={{
              position: "absolute",
              left: playheadX * ((trackW - 28) / trackW) - 5,
              top: -2,
              width: 12,
              height: 12,
              borderRadius: 3,
              backgroundColor: sparkColor,
              boxShadow: `0 0 12px ${sparkColor}`,
              zIndex: 3,
            }}
          />

          {/* Pure Pixel Running DaFeiYu */}
          <div
            style={{
              position: "absolute",
              left: playheadX * ((trackW - 28) / trackW),
              bottom: 6,
              transform: `translateX(-50%) translateY(${hopY}px) rotate(${tiltDeg}deg) scale(${scaleX}, ${scaleY})`,
              transformOrigin: "50% 100%",
              zIndex: 4,
            }}
          >
            <PixelRunningDaFeiYu stepAlt={stepAlt} />
          </div>

          {/* Duration-Proportional Segmented Track */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              display: "flex",
              alignItems: "center",
              gap: segGap,
            }}
          >
            {chapters.map((ch) => {
              const end = ch.startFrame + ch.durationFrames;
              const done = globalFrame >= end;
              const active = globalFrame >= ch.startFrame && globalFrame < end;
              const pct = done
                ? 100
                : active
                ? clamp01((globalFrame - ch.startFrame) / Math.max(1, ch.durationFrames)) * 100
                : 0;

              return (
                <div
                  key={ch.id}
                  style={{
                    flexGrow: ch.durationFrames,
                    flexBasis: 0,
                    height: active ? 8 : 6,
                    borderRadius: 999,
                    backgroundColor: trackBg,
                    overflow: "hidden",
                    position: "relative",
                  }}
                >
                  <div
                    style={{
                      position: "absolute",
                      inset: 0,
                      width: `${pct}%`,
                      borderRadius: 999,
                      background: active ? activeGradient : done ? doneGradient : "transparent",
                    }}
                  />
                </div>
              );
            })}
          </div>
        </div>

        {/* Proportional Chapter Labels */}
        <div
          style={{
            marginTop: 8,
            display: "flex",
            alignItems: "center",
            gap: segGap,
          }}
        >
          {chapters.map((ch) => {
            const end = ch.startFrame + ch.durationFrames;
            const done = globalFrame >= end;
            const active = globalFrame >= ch.startFrame && globalFrame < end;
            return (
              <div
                key={ch.id}
                style={{
                  flexGrow: ch.durationFrames,
                  flexBasis: 0,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 5,
                  minWidth: 0,
                }}
              >
                {active && (
                  <span
                    style={{
                      width: 7,
                      height: 7,
                      borderRadius: 2,
                      backgroundColor: sparkColor,
                      flexShrink: 0,
                    }}
                  />
                )}
                <span
                  style={{
                    fontSize: 18,
                    fontWeight: active ? 900 : 700,
                    color: active
                      ? lightSurface
                        ? "#1E3A8A"
                        : "#FBBF24"
                      : lightSurface
                      ? done
                        ? "rgba(15,23,42,0.72)"
                        : "rgba(15,23,42,0.42)"
                      : done
                      ? "rgba(248,250,252,0.76)"
                      : "rgba(248,250,252,0.44)",
                    whiteSpace: "nowrap",
                    letterSpacing: "0.01em",
                  }}
                >
                  {ch.durationFrames < 1450 ? (ch.shortLabel ?? ch.label) : ch.label}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
