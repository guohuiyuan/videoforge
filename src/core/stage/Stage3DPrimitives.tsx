import React from "react";
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { clamp01, easeInOutCubic, easeOutExpo, lerp, seg } from "../../lib/motion";
import type { SubtitleCue } from "../../types/video";
import { FONT_MONO, FONT_SANS } from "../chrome/TopPixelRunnerBar";

export type SurfaceKind =
  | "cream"
  | "mint"
  | "sky"
  | "blush"
  | "dark"
  | "chalkboard"
  | "blackout";

/** Minimalist high-whitespace editorial surfaces (60%+ breathing room). */
export const EditorialSurface: React.FC<{ surface: SurfaceKind }> = ({ surface }) => {
  const styles: Record<SurfaceKind, React.CSSProperties> = {
    cream: {
      backgroundColor: "#F5F4F0",
      backgroundImage:
        "radial-gradient(circle at 50% 35%, rgba(255,255,255,0.85) 0%, rgba(245,244,240,0) 65%)",
    },
    mint: {
      backgroundColor: "#EAF6EE",
      backgroundImage:
        "radial-gradient(circle at 50% 30%, rgba(255,255,255,0.75) 0%, rgba(234,246,238,0) 68%)",
    },
    sky: {
      backgroundColor: "#EAF3FE",
      backgroundImage:
        "radial-gradient(circle at 50% 30%, rgba(255,255,255,0.80) 0%, rgba(234,243,254,0) 68%)",
    },
    blush: {
      backgroundColor: "#FBF0ED",
      backgroundImage:
        "radial-gradient(circle at 50% 35%, rgba(255,255,255,0.80) 0%, rgba(251,240,237,0) 68%)",
    },
    dark: {
      backgroundColor: "#111318",
      backgroundImage:
        "radial-gradient(circle at 50% 35%, rgba(56,189,248,0.12) 0%, rgba(17,19,24,0) 62%)",
    },
    chalkboard: {
      backgroundColor: "#193228",
      backgroundImage:
        "radial-gradient(circle at 50% 42%, rgba(46,96,76,0.35) 0%, rgba(20,42,33,0.94) 76%)",
    },
    blackout: {
      backgroundColor: "#040507",
    },
  };
  return <AbsoluteFill style={styles[surface]} />;
};

/** Clean white bold outlined subtitle with zero black box clutter. */
export const CleanSubtitle: React.FC<{
  subtitles: SubtitleCue[];
  globalFrame: number;
  bottom?: number;
  fontSize?: number;
}> = ({ subtitles, globalFrame, bottom = 396, fontSize = 48 }) => {
  const active = subtitles.find((s) => globalFrame >= s.startFrame && globalFrame < s.endFrame);
  if (!active) return null;

  return (
    <div
      style={{
        position: "absolute",
        bottom,
        left: 52,
        right: 92,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        zIndex: 70,
      }}
    >
      <div
        style={{
          color: "#FFFFFF",
          fontSize,
          fontWeight: 900,
          lineHeight: 1.28,
          textAlign: "center",
          fontFamily: FONT_SANS,
          letterSpacing: "0.02em",
          WebkitTextStroke: "2.4px #111827",
          paintOrder: "stroke fill",
          textShadow: "0 4px 14px rgba(0, 0, 0, 0.55), 0 1px 3px rgba(0, 0, 0, 0.85)",
        }}
      >
        {active.text}
      </div>
    </div>
  );
};

/** Uncropped aspect-ratio-preserving 3D floating cinema screen (safe for 16:9 footage inside 9:16). */
export const FloatingVideo3D: React.FC<{
  src: string;
  aspectRatio: number;
  width: number;
  startFrom?: number;
  playbackRate?: number;
  muted?: boolean;
  volume?: number;
  rotateY?: number;
  rotateX?: number;
  caption?: string;
  badge?: string;
  badgeColor?: string;
  enterDelay?: number;
}> = ({
  src,
  aspectRatio,
  width,
  startFrom = 0,
  playbackRate = 1,
  muted = true,
  volume = 1,
  rotateY = 0,
  rotateX = 0,
  caption,
  badge,
  badgeColor = "#2563EB",
  enterDelay = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const p = easeOutExpo(seg(t, enterDelay, enterDelay + 0.45));
  const h = Math.round(width / aspectRatio);

  return (
    <div
      style={{
        width,
        opacity: clamp01(p * 2),
        transform: `perspective(1200px) translateY(${lerp(42, 0, p)}px) rotateX(${lerp(
          rotateX + 10,
          rotateX,
          p
        )}deg) rotateY(${lerp(rotateY - 12, rotateY, p)}deg) scale(${lerp(0.92, 1, p)})`,
        transformStyle: "preserve-3d",
      }}
    >
      <div
        style={{
          width,
          height: h,
          borderRadius: 26,
          overflow: "hidden",
          backgroundColor: "#090B10",
          boxShadow: "0 28px 65px rgba(15, 23, 42, 0.22), 0 4px 14px rgba(15, 23, 42, 0.12)",
          border: "1.5px solid rgba(15, 23, 42, 0.10)",
          position: "relative",
        }}
      >
        <OffthreadVideo
          src={staticFile(src)}
          muted={muted}
          volume={volume}
          startFrom={startFrom}
          playbackRate={playbackRate}
          style={{ width: "100%", height: "100%", objectFit: "contain", backgroundColor: "#090B10" }}
        />
        {badge && (
          <div
            style={{
              position: "absolute",
              top: 18,
              left: 18,
              padding: "8px 18px",
              borderRadius: 999,
              backgroundColor: badgeColor,
              color: "#FFFFFF",
              fontFamily: FONT_SANS,
              fontSize: 22,
              fontWeight: 900,
              boxShadow: "0 6px 16px rgba(0,0,0,0.28)",
            }}
          >
            {badge}
          </div>
        )}
      </div>
      {caption && (
        <div
          style={{
            marginTop: 14,
            textAlign: "center",
            fontFamily: FONT_SANS,
            fontSize: 26,
            fontWeight: 700,
            color: "#475569",
          }}
        >
          {caption}
        </div>
      )}
    </div>
  );
};

/** macOS-style 3D floating window for timelines, code, scripts, and comparisons. */
export const MacWindow3D: React.FC<{
  title: string;
  dark?: boolean;
  width?: number;
  rotateY?: number;
  rotateX?: number;
  children: React.ReactNode;
}> = ({ title, dark = true, width = 940, rotateY = 0, rotateX = 0, children }) => (
  <div
    style={{
      width,
      borderRadius: 24,
      overflow: "hidden",
      backgroundColor: dark ? "#16181F" : "#FFFFFF",
      border: dark ? "1px solid rgba(255,255,255,0.12)" : "1px solid rgba(15,23,42,0.10)",
      boxShadow: "0 30px 70px rgba(15, 23, 42, 0.24)",
      transform: `perspective(1200px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`,
    }}
  >
    <div
      style={{
        height: 46,
        padding: "0 20px",
        backgroundColor: dark ? "#20232D" : "#F1F5F9",
        borderBottom: dark
          ? "1px solid rgba(255,255,255,0.08)"
          : "1px solid rgba(15,23,42,0.08)",
        display: "flex",
        alignItems: "center",
        gap: 10,
      }}
    >
      <span style={{ width: 13, height: 13, borderRadius: "50%", backgroundColor: "#FF5F56" }} />
      <span style={{ width: 13, height: 13, borderRadius: "50%", backgroundColor: "#FFBD2E" }} />
      <span style={{ width: 13, height: 13, borderRadius: "50%", backgroundColor: "#27C93F" }} />
      <span
        style={{
          marginLeft: 12,
          fontFamily: FONT_MONO,
          fontSize: 19,
          fontWeight: 700,
          color: dark ? "#94A3B8" : "#475569",
        }}
      >
        {title}
      </span>
    </div>
    <div>{children}</div>
  </div>
);

/** 3D perspective flying grid of covers (supports arbitrary multiples of columns). */
export const CoverWall3D: React.FC<{
  covers: string[];
  progress01: number;
  columns?: number;
}> = ({ covers, progress01, columns = 3 }) => {
  const scrollY = lerp(120, -680, easeInOutCubic(progress01));
  const rotX = lerp(34, 18, progress01);
  const rotZ = lerp(-14, -4, progress01);
  const scale = lerp(0.95, 1.22, easeOutExpo(progress01));

  const rows: string[][] = [];
  for (let i = 0; i < covers.length; i += columns) {
    rows.push(covers.slice(i, i + columns));
  }

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        perspective: 1100,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          width: 1260,
          transform: `rotateX(${rotX}deg) rotateZ(${rotZ}deg) translateY(${scrollY}px) scale(${scale})`,
          transformStyle: "preserve-3d",
          display: "flex",
          flexDirection: "column",
          gap: 24,
        }}
      >
        {rows.map((row, rIdx) => (
          <div key={rIdx} style={{ display: "flex", gap: 24 }}>
            {row.map((src, cIdx) => (
              <div
                key={cIdx}
                style={{
                  flex: 1,
                  height: 235,
                  borderRadius: 18,
                  overflow: "hidden",
                  backgroundColor: "#0F172A",
                  boxShadow: "0 18px 36px rgba(15, 23, 42, 0.25)",
                  border: "2px solid rgba(255,255,255,0.85)",
                }}
              >
                <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

export const HairlinePointer3D: React.FC<{
  ax: number;
  ay: number;
  ex: number;
  ey: number;
  endX: number;
  label: string;
  sub: string;
  delaySec: number;
  color?: string;
}> = ({ ax, ay, ex, ey, endX, label, sub, delaySec, color = "#2563EB" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const p = easeOutExpo(seg(t, delaySec, delaySec + 0.4));
  const tp = easeOutExpo(seg(t, delaySec + 0.16, delaySec + 0.44));
  if (p <= 0.01) return null;

  const totalLen = Math.hypot(ex - ax, ey - ay) + Math.abs(endX - ex) + 4;
  const alignRight = endX < ex;

  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 35 }}>
      <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <circle cx={ax} cy={ay} r={12 * p} fill={`${color}35`} />
        <circle cx={ax} cy={ay} r={6 * p} fill={color} />
        <polyline
          points={`${ax},${ay} ${ex},${ey} ${endX},${ey}`}
          fill="none"
          stroke={color}
          strokeWidth={3.5}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={totalLen}
          strokeDashoffset={totalLen * (1 - p)}
        />
      </svg>
      <div
        style={{
          position: "absolute",
          left: alignRight ? undefined : endX + 10,
          right: alignRight ? `calc(100% - ${endX - 10}px)` : undefined,
          top: ey - 28,
          opacity: tp,
          transform: `translateY(${(1 - tp) * 8}px)`,
          padding: "8px 16px",
          borderRadius: 12,
          backgroundColor: "rgba(255, 255, 255, 0.94)",
          boxShadow: "0 10px 26px rgba(15, 23, 42, 0.22)",
          fontFamily: FONT_SANS,
          whiteSpace: "nowrap",
        }}
      >
        <div style={{ fontSize: 24, fontWeight: 900, color: "#0F172A" }}>{label}</div>
        <div style={{ fontSize: 18, fontWeight: 700, color, marginTop: 1 }}>{sub}</div>
      </div>
    </div>
  );
};
