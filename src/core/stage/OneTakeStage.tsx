import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import {
  clamp01,
  easeInCubic,
  easeInOutCubic,
  easeOutBack,
  easeOutExpo,
  lerp,
  seg,
  ssstep,
} from "../../lib/motion";

export const FONT_SANS =
  '"HarmonyOS Sans SC", "MiSans", "PingFang SC", "Microsoft YaHei UI", "Noto Sans SC", sans-serif';
export const FONT_MONO = '"JetBrains Mono", "Cascadia Code", Consolas, monospace';

/** Exact curated tokens from feitangyuan/onetake looks/looks.json (`dusk` & `paper`) */
export const LOOKS = {
  dusk: {
    ground: "#15131c",
    deep: "#08070b",
    line: "rgba(239, 236, 230, 0.14)",
    lineStrong: "rgba(239, 236, 230, 0.28)",
    mute: "#8e8a9c",
    ink: "#efece6",
    accent: "#7c6cff",
    accent2: "#f4c64f",
    green: "#34d399",
    red: "#f87171",
  },
  paper: {
    ground: "#f8f8f6",
    deep: "#ededea",
    line: "#e2e2dd",
    lineStrong: "#c8c8c0",
    mute: "#7d7d78",
    ink: "#161616",
    accent: "#17a05e",
    accent2: "#b42323",
    blue: "#2563eb",
    amber: "#d97706",
  },
} as const;

export type LookName = "dusk" | "paper";

export interface ProportionalChapter {
  id: string;
  label: string;
  shortLabel: string;
  startFrame: number;
  durationFrames: number;
}

/**
 * OneTake Ground + Far Parallax Dot Lattice (OM.lattice concept)
 * 70% clean breathing air with a subtle radial glow and far dot grid so camera moves read organically.
 */
export const OneTakeGround: React.FC<{
  look: LookName;
  latticeOffsetX?: number;
  latticeOffsetY?: number;
}> = ({ look, latticeOffsetX = 0, latticeOffsetY = 0 }) => {
  const isDusk = look === "dusk";
  const tk = LOOKS[look];
  return (
    <AbsoluteFill
      style={{
        backgroundColor: tk.ground,
        backgroundImage: isDusk
          ? `radial-gradient(ellipse at 50% 42%, rgba(124, 108, 255, 0.11) 0%, rgba(21, 19, 28, 0) 58%, rgba(8, 7, 11, 0.65) 100%)`
          : `radial-gradient(ellipse at 50% 42%, rgba(255, 255, 255, 0.7) 0%, rgba(248, 248, 246, 0) 62%, rgba(220, 220, 214, 0.45) 100%)`,
      }}
    >
      {/* Far dot lattice sliding gently with camera */}
      <div
        style={{
          position: "absolute",
          inset: -120,
          backgroundImage: isDusk
            ? "radial-gradient(rgba(239, 236, 230, 0.15) 1.4px, transparent 1.4px)"
            : "radial-gradient(rgba(22, 22, 22, 0.11) 1.3px, transparent 1.3px)",
          backgroundSize: "52px 52px",
          transform: `translate(${latticeOffsetX % 52}px, ${latticeOffsetY % 52}px)`,
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};

/**
 * Whisper-clean borderless corner tag (NO chunky top bar box!)
 */
export const FloatingCornerLabel: React.FC<{
  index?: string;
  title: string;
  en?: string;
  look: LookName;
  overMedia?: boolean;
}> = ({ index, title, en, look, overMedia = false }) => {
  const lightText = look === "dusk" || overMedia;
  return (
    <div
      style={{
        position: "absolute",
        top: 30,
        left: 52,
        right: 52,
        display: "flex",
        alignItems: "baseline",
        justifyContent: "space-between",
        pointerEvents: "none",
        zIndex: 25,
        fontFamily: FONT_SANS,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          gap: 14,
          textShadow: overMedia ? "0 2px 14px rgba(0,0,0,0.65)" : "none",
        }}
      >
        {index && (
          <span
            style={{
              fontSize: 18,
              fontWeight: 800,
              fontFamily: FONT_MONO,
              color: lightText ? LOOKS.dusk.accent2 : LOOKS.paper.accent,
              letterSpacing: "0.06em",
            }}
          >
            {index}
          </span>
        )}
        <span
          style={{
            fontSize: 22,
            fontWeight: 800,
            color: lightText ? "#efece6" : "#161616",
            letterSpacing: "0.01em",
          }}
        >
          {title}
        </span>
        {en && (
          <span
            style={{
              fontSize: 15,
              fontWeight: 600,
              fontFamily: FONT_MONO,
              color: lightText ? "rgba(239,236,230,0.62)" : "#83837f",
              marginLeft: 2,
            }}
          >
            {en}
          </span>
        )}
      </div>

      <div
        style={{
          fontSize: 14,
          fontWeight: 700,
          fontFamily: FONT_MONO,
          color: lightText ? "rgba(239,236,230,0.55)" : "#83837f",
          letterSpacing: "0.08em",
          textShadow: overMedia ? "0 2px 10px rgba(0,0,0,0.65)" : "none",
        }}
      >
        9 CAMERA MOVES
      </div>
    </div>
  );
};

/**
 * Procedural 30fps Articulated SVG Mini Runner (zero-asset fallback for open-source know2video users)
 */
const VectorMiniRunner: React.FC<{ phase: number; color: string; accent: string }> = ({
  phase,
  color,
  accent,
}) => {
  const legA = Math.sin(phase) * 34;
  const legB = Math.sin(phase + Math.PI) * 34;
  const armA = Math.sin(phase + Math.PI) * 30;
  const armB = Math.sin(phase) * 30;
  const bounce = -Math.abs(Math.sin(phase)) * 3.5;

  return (
    <svg width={34} height={42} viewBox="0 0 34 42" style={{ overflow: "visible" }}>
      <g transform={`translate(17, ${20 + bounce}) rotate(10)`}>
        {/* Back arm */}
        <g transform={`translate(0, -4) rotate(${armB})`}>
          <line x1={0} y1={0} x2={0} y2={10} stroke={accent} strokeWidth={3} strokeLinecap="round" opacity={0.72} />
        </g>
        {/* Back leg */}
        <g transform={`translate(0, 6) rotate(${legB})`}>
          <line x1={0} y1={0} x2={0} y2={12} stroke={color} strokeWidth={3.4} strokeLinecap="round" opacity={0.62} />
        </g>
        {/* Head */}
        <circle cx={1} cy={-12} r={5.4} fill={color} />
        {/* Cute scarf / ribbon tail */}
        <path
          d={`M -3 -7 Q ${-10 - Math.sin(phase) * 2} ${-8 + Math.cos(phase) * 2} -14 ${-4 + Math.sin(phase) * 2.5}`}
          fill="none"
          stroke={accent}
          strokeWidth={2.6}
          strokeLinecap="round"
        />
        {/* Torso */}
        <line x1={0} y1={-6} x2={0} y2={6} stroke={color} strokeWidth={4.2} strokeLinecap="round" />
        {/* Front leg */}
        <g transform={`translate(0, 6) rotate(${legA})`}>
          <line x1={0} y1={0} x2={0} y2={12} stroke={color} strokeWidth={3.6} strokeLinecap="round" />
        </g>
        {/* Front arm */}
        <g transform={`translate(0, -4) rotate(${armA})`}>
          <line x1={0} y1={0} x2={0} y2={10} stroke={accent} strokeWidth={3.2} strokeLinecap="round" />
        </g>
      </g>
    </svg>
  );
};

export interface RunnerChapterBarProps {
  chapters: ProportionalChapter[];
  globalFrame: number;
  look: LookName;
  overMedia?: boolean;
  /** "sprite" renders the animated running chibi character PNG; "vector" renders the built-in articulated SVG runner */
  runnerMode?: "sprite" | "vector";
  /** Relative path under public/ for the running character sprite (facing right) */
  runnerSrc?: string;
}

/**
 * Floating Borderless Proportional Chapter Rail with Animated Running Character
 * - Zero heavy Excel status bar / zero vertical grid dividers
 * - Strictly proportional rounded pill segments with breathing gaps
 * - Animated running character sprinting on top of the active playhead with stride physics & dust puffs
 */
export const RunnerChapterBar: React.FC<RunnerChapterBarProps> = ({
  chapters,
  globalFrame,
  look,
  overMedia = false,
  runnerMode = "sprite",
  runnerSrc = "characters/dafeiyu-fullbody/full_run_right.png",
}) => {
  const { fps, width } = useVideoConfig();
  const isDark = look === "dusk" || overMedia;
  const t = globalFrame / fps;

  const sidePad = 52;
  const segGap = 8;
  const trackW = Math.max(320, width - sidePad * 2);
  const totalFrames = Math.max(
    1,
    chapters.reduce((sum, ch) => sum + Math.max(1, ch.durationFrames), 0)
  );
  const barsW = Math.max(1, trackW - Math.max(0, chapters.length - 1) * segGap);

  // Compute exact pixel X of the playhead accounting for inter-segment breathing gaps
  let playheadX = trackW;
  let accumFrames = 0;
  let foundActive = false;
  for (let i = 0; i < chapters.length; i++) {
    const ch = chapters[i];
    const start = ch.startFrame;
    const end = ch.startFrame + ch.durationFrames;
    if (globalFrame < end) {
      const localFrac = clamp01((globalFrame - start) / Math.max(1, ch.durationFrames));
      playheadX =
        i * segGap +
        ((accumFrames + localFrac * ch.durationFrames) / totalFrames) * barsW;
      foundActive = true;
      break;
    }
    accumFrames += ch.durationFrames;
  }
  if (!foundActive && globalFrame <= 0) playheadX = 0;
  playheadX = Math.max(14, Math.min(trackW - 14, playheadX));

  // Energetic chibi stride cycle (~3.1 steps/sec)
  const strideHz = 3.1;
  const phase = t * Math.PI * 2 * strideHz;
  const hopUnit = Math.abs(Math.sin(phase)); // 0 at foot contact, 1 at peak hop
  const hopY = -hopUnit * 7.5;
  const tiltDeg = 4.5 + Math.sin(phase) * 5.2;
  const scaleX = lerp(1.06, 0.96, hopUnit);
  const scaleY = lerp(0.94, 1.05, hopUnit);
  const shadowScale = lerp(1.05, 0.68, hopUnit);

  // 3 staggered dust puffs kicking up behind the runner's heel
  const puffs = [0, 0.33, 0.66].map((offset, idx) => {
    const p = (t * strideHz + offset) % 1;
    return {
      key: idx,
      dx: -16 - p * 28,
      dy: -3 - Math.sin(p * Math.PI) * 9 - p * 4,
      size: 5 + p * 6,
      opacity: (1 - p) * (p < 0.15 ? p / 0.15 : 1) * (isDark ? 0.52 : 0.36),
    };
  });

  const activeGradient = isDark
    ? "linear-gradient(90deg, #7c6cff 0%, #f4c64f 100%)"
    : "linear-gradient(90deg, #17a05e 0%, #2563eb 100%)";
  const doneGradient = isDark
    ? "linear-gradient(90deg, rgba(124,108,255,0.72) 0%, rgba(167,139,250,0.82) 100%)"
    : "linear-gradient(90deg, rgba(23,160,94,0.62) 0%, rgba(52,211,153,0.74) 100%)";
  const trackBg = isDark ? "rgba(239, 236, 230, 0.15)" : "rgba(22, 22, 22, 0.10)";
  const sparkColor = isDark ? "#f4c64f" : "#17a05e";

  return (
    <>
      {/* Subtle borderless vignette scrim ONLY over full-bleed media so labels & runner pop cleanly */}
      {overMedia && (
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: 0,
            height: 108,
            background:
              "linear-gradient(to top, rgba(8,7,11,0.78) 0%, rgba(8,7,11,0.34) 55%, rgba(8,7,11,0) 100%)",
            pointerEvents: "none",
            zIndex: 31,
          }}
        />
      )}

      <div
        style={{
          position: "absolute",
          bottom: 11,
          left: sidePad,
          right: sidePad,
          fontFamily: FONT_SANS,
          pointerEvents: "none",
          zIndex: 32,
        }}
      >
        {/* Running Character + Dust Puffs riding directly on top of the proportional rail */}
        <div
          style={{
            position: "relative",
            height: 6,
            width: "100%",
          }}
        >
          {/* Trailing animated dust puffs */}
          {puffs.map((pf) => (
            <div
              key={pf.key}
              style={{
                position: "absolute",
                left: playheadX + pf.dx,
                top: pf.dy,
                width: pf.size,
                height: pf.size,
                borderRadius: "50%",
                backgroundColor: isDark ? "#f4c64f" : "#17a05e",
                opacity: pf.opacity,
                filter: "blur(0.6px)",
              }}
            />
          ))}

          {/* Dynamic ground shadow oval under runner's shoes */}
          <div
            style={{
              position: "absolute",
              left: playheadX - 15,
              top: -1,
              width: 30,
              height: 6,
              borderRadius: "50%",
              backgroundColor: isDark ? "rgba(0,0,0,0.55)" : "rgba(22,22,22,0.18)",
              filter: "blur(2px)",
              transform: `scaleX(${shadowScale})`,
              zIndex: 2,
            }}
          />

          {/* Glowing playhead bead right at the tip of the progress fill */}
          <div
            style={{
              position: "absolute",
              left: playheadX - 5,
              top: -2,
              width: 10,
              height: 10,
              borderRadius: "50%",
              backgroundColor: sparkColor,
              boxShadow: isDark
                ? "0 0 12px rgba(244, 198, 79, 0.9), 0 0 4px #ffffff"
                : "0 0 10px rgba(23, 160, 94, 0.7), 0 0 3px #ffffff",
              zIndex: 3,
            }}
          />

          {/* The Running Character */}
          <div
            style={{
              position: "absolute",
              left: playheadX,
              bottom: 3,
              transform: `translateX(-50%) translateY(${hopY}px) rotate(${tiltDeg}deg) scale(${scaleX}, ${scaleY})`,
              transformOrigin: "50% 100%",
              zIndex: 4,
            }}
          >
            {runnerMode === "vector" ? (
              <VectorMiniRunner
                phase={phase}
                color={isDark ? "#efece6" : "#161616"}
                accent={sparkColor}
              />
            ) : (
              <Img
                src={staticFile(runnerSrc)}
                style={{
                  height: 54,
                  width: "auto",
                  display: "block",
                  objectFit: "contain",
                  filter: isDark
                    ? "drop-shadow(0 0 1.6px rgba(255,255,255,0.9)) drop-shadow(0 4px 10px rgba(8,7,11,0.55))"
                    : "drop-shadow(0 3px 8px rgba(22,22,22,0.22))",
                }}
              />
            )}
          </div>

          {/* Strictly Duration-Proportional Segmented Pill Track */}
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
                    height: active ? 6 : 5,
                    borderRadius: 999,
                    backgroundColor: trackBg,
                    overflow: "hidden",
                    position: "relative",
                  }}
                >
                  <div
                    style={{
                      position: "absolute",
                      top: 0,
                      bottom: 0,
                      left: 0,
                      width: `${pct}%`,
                      borderRadius: 999,
                      background: active ? activeGradient : done ? doneGradient : "transparent",
                      boxShadow: active
                        ? isDark
                          ? "0 0 12px rgba(244, 198, 79, 0.55)"
                          : "0 0 8px rgba(23, 160, 94, 0.35)"
                        : "none",
                    }}
                  />
                </div>
              );
            })}
          </div>
        </div>

        {/* Clean Borderless Concrete Chapter Labels Below Track */}
        <div
          style={{
            marginTop: 7,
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
                  gap: 6,
                  minWidth: 0,
                }}
              >
                {active && (
                  <span
                    style={{
                      width: 6,
                      height: 6,
                      borderRadius: "50%",
                      backgroundColor: sparkColor,
                      boxShadow: isDark
                        ? "0 0 8px rgba(244, 198, 79, 0.85)"
                        : "0 0 6px rgba(23, 160, 94, 0.5)",
                      flexShrink: 0,
                    }}
                  />
                )}
                <span
                  style={{
                    fontSize: ch.durationFrames < 700 ? 13 : 14,
                    fontWeight: active ? 800 : 600,
                    color: active
                      ? isDark
                        ? "#f4c64f"
                        : "#161616"
                      : isDark
                      ? done
                        ? "rgba(239,236,230,0.72)"
                        : "rgba(239,236,230,0.40)"
                      : done
                      ? "rgba(22,22,22,0.68)"
                      : "rgba(22,22,22,0.38)",
                    whiteSpace: "nowrap",
                    letterSpacing: "0.02em",
                    textShadow: overMedia ? "0 1px 8px rgba(0,0,0,0.8)" : "none",
                  }}
                >
                  {ch.durationFrames < 750 ? ch.shortLabel : ch.label}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </>
  );
};

/** Backwards-compatible alias pointing to the upgraded RunnerChapterBar */
export const HairlineChapterBar = RunnerChapterBar;

/**
 * Minimal Cinema Subtitle (clean readable scrim, raised above the running character track)
 */
export const CinemaSubtitle: React.FC<{ text: string; look: LookName; overMedia?: boolean }> = ({
  text,
  look,
  overMedia = false,
}) => {
  const isLightGround = look === "paper" && !overMedia;
  return (
    <div
      style={{
        position: "absolute",
        bottom: 94,
        left: 120,
        right: 120,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        zIndex: 30,
      }}
    >
      <div
        style={{
          maxWidth: 1480,
          padding: "8px 24px",
          borderRadius: 8,
          backgroundColor: isLightGround ? "rgba(22, 22, 22, 0.88)" : "rgba(8, 7, 11, 0.76)",
          backdropFilter: "blur(8px)",
          color: "#efece6",
          fontSize: 28,
          fontWeight: 700,
          lineHeight: 1.32,
          letterSpacing: "0.025em",
          textAlign: "center",
          fontFamily: FONT_SANS,
        }}
      >
        {text}
      </div>
    </div>
  );
};

/**
 * OneTake Continuous Camera Transition Wrapper
 */
export type OneTakeMove = "dolly-in" | "pan-left" | "whip-right" | "zoom-out" | "iris";

export const OneTakeTransition: React.FC<{
  durationFrames: number;
  enter: OneTakeMove;
  exit?: "pan-left" | "dolly-out" | "whip-right" | "none";
  children: React.ReactNode;
}> = ({ durationFrames, enter, exit = "pan-left", children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const ep = easeOutExpo(clamp01(frame / 11));
  const exitFrames = 7;
  const xp = exit === "none" ? 0 : easeInCubic(clamp01((frame - (durationFrames - exitFrames)) / exitFrames));

  let tx = 0;
  let scale = 1;
  let blurPx = 0;
  let clipPath: string | undefined;
  let opacity = 1;

  if (enter === "pan-left") {
    tx += (1 - ep) * 160;
    opacity *= clamp01(frame / 5);
  } else if (enter === "whip-right") {
    const wp = easeInOutCubic(clamp01(frame / 9));
    tx += (1 - wp) * 460;
    blurPx += Math.sin(wp * Math.PI) * 18;
  } else if (enter === "dolly-in") {
    scale *= 0.94 + 0.06 * ep;
    opacity *= clamp01(frame / 6);
  } else if (enter === "zoom-out") {
    scale *= 1.08 - 0.08 * ep;
    opacity *= clamp01(frame / 6);
  } else if (enter === "iris") {
    clipPath = `circle(${14 + 130 * ep}% at 50% 48%)`;
  }

  if (xp > 0) {
    if (exit === "pan-left") {
      tx -= xp * 120;
      opacity *= 1 - xp;
    } else if (exit === "whip-right") {
      tx -= xp * 420;
      blurPx += xp * 16;
      opacity *= 1 - xp * 0.7;
    } else if (exit === "dolly-out") {
      scale *= 1 - xp * 0.05;
      opacity *= 1 - xp;
    }
  }

  // Gentle organic operator hand drift (disabled near end for clean hold)
  const driftEnv = 1 - seg(t, durationFrames / fps - 1.5, durationFrames / fps - 0.6);
  const dx = Math.sin(t * 0.7) * 2.0 * driftEnv;
  const dy = Math.cos(t * 0.55) * 1.6 * driftEnv;

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        opacity,
        clipPath,
        filter: blurPx > 0.4 ? `blur(${blurPx.toFixed(1)}px)` : undefined,
        transform: `translate(${tx + dx}px, ${dy}px) scale(${scale})`,
        transformOrigin: "50% 48%",
        willChange: "transform",
      }}
    >
      {children}
    </div>
  );
};

/**
 * OneTake Animated Cursor — "the viewer must see the cause, not just the effect"
 */
export interface CursorKnot {
  t: number;
  x: number;
  y: number;
  click?: boolean;
}

export const OneTakeCursor: React.FC<{ knots: CursorKnot[] }> = ({ knots }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  if (knots.length === 0) return null;

  const first = knots[0];
  const last = knots[knots.length - 1];
  const op = seg(t, first.t - 0.14, first.t + 0.14) * (1 - seg(t, last.t + 0.4, last.t + 0.7));
  if (op <= 0.01) return null;

  let x = first.x;
  let y = first.y;
  for (let i = 0; i < knots.length - 1; i++) {
    const a = knots[i];
    const b = knots[i + 1];
    if (t >= a.t && t <= b.t) {
      const p = ssstep(seg(t, a.t, b.t));
      x = lerp(a.x, b.x, p);
      y = lerp(a.y, b.y, p);
      break;
    } else if (t > b.t) {
      x = b.x;
      y = b.y;
    }
  }

  let press = 0;
  let ripple = 0;
  for (const k of knots) {
    if (!k.click) continue;
    const dt = t - k.t;
    if (dt >= 0 && dt <= 0.42) {
      press = Math.max(press, dt < 0.12 ? 1 - dt / 0.12 : 0);
      ripple = Math.max(ripple, dt / 0.42);
    }
  }

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        transform: `translate(${x}px, ${y}px)`,
        opacity: op,
        zIndex: 45,
        pointerEvents: "none",
      }}
    >
      {ripple > 0 && ripple < 1 && (
        <div
          style={{
            position: "absolute",
            left: -24,
            top: -24,
            width: 48,
            height: 48,
            borderRadius: "50%",
            border: "3px solid #7c6cff",
            opacity: 1 - ripple,
            transform: `scale(${0.4 + ripple * 1.4})`,
          }}
        />
      )}
      <svg
        width={38}
        height={38}
        viewBox="0 0 36 36"
        style={{
          transform: `scale(${1 - press * 0.16})`,
          transformOrigin: "4px 4px",
          filter: "drop-shadow(0 5px 10px rgba(0,0,0,0.32))",
        }}
      >
        <path
          d="M5 3 L5 28 L12 21 L17 31 L21 29 L16 19 L26 19 Z"
          fill="#161616"
          stroke="#ffffff"
          strokeWidth={2.6}
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
};

/**
 * Razor-thin Borderless SVG Pointer Line (replaces chunky boxed callouts!)
 */
export const HairlinePointer: React.FC<{
  ax: number;
  ay: number;
  ex: number;
  ey: number;
  endX: number;
  label: string;
  sub?: string;
  delaySec: number;
  color?: string;
}> = ({ ax, ay, ex, ey, endX, label, sub, delaySec, color = "#f4c64f" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const p = easeOutExpo(seg(t, delaySec, delaySec + 0.44));
  const tp = easeOutExpo(seg(t, delaySec + 0.22, delaySec + 0.52));
  if (p <= 0.01) return null;

  const totalLen = Math.hypot(ex - ax, ey - ay) + Math.abs(endX - ex) + 4;
  const alignRight = endX < ex;

  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 22 }}>
      <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <circle cx={ax} cy={ay} r={9 * p} fill={`${color}33`} />
        <circle cx={ax} cy={ay} r={4.5 * p} fill={color} />
        <polyline
          points={`${ax},${ay} ${ex},${ey} ${endX},${ey}`}
          fill="none"
          stroke={color}
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={totalLen}
          strokeDashoffset={totalLen * (1 - p)}
        />
      </svg>
      <div
        style={{
          position: "absolute",
          left: alignRight ? undefined : endX + 12,
          right: alignRight ? `calc(100% - ${endX - 12}px)` : undefined,
          top: ey - 20,
          opacity: tp,
          transform: `translateY(${(1 - tp) * 10}px)`,
          fontFamily: FONT_SANS,
          whiteSpace: "nowrap",
          textShadow: "0 2px 14px rgba(8,7,11,0.92)",
        }}
      >
        <div style={{ fontSize: 21, fontWeight: 900, color: "#efece6" }}>{label}</div>
        {sub && <div style={{ fontSize: 15, fontWeight: 700, color, marginTop: 2 }}>{sub}</div>}
      </div>
    </div>
  );
};

/**
 * Full-Body Dafeiyu Character Sticker sitting cleanly on open ground (zero clutter)
 */
export const FullBodyDafeiyu: React.FC<{
  src: string;
  motion?: "float" | "bounce" | "shake";
  height?: number;
  style?: React.CSSProperties;
}> = ({ src, motion = "float", height = 430, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const enterP = clamp01(t / 0.36);
  const scaleEnter = 0.8 + 0.2 * easeOutBack(enterP, 1.3);
  const opacity = interpolate(t, [0, 0.14], [0, 1], { extrapolateRight: "clamp" });

  let dx = 0;
  let dy = Math.sin(t * 2.3) * 5;
  let rot = Math.sin(t * 1.5) * 0.8;
  if (motion === "bounce") {
    dy = -Math.abs(Math.sin(t * 3.8)) * 8;
    rot = Math.sin(t * 2.1) * 1.6;
  } else if (motion === "shake") {
    const decay = clamp01(1 - t / 0.65);
    dx = Math.sin(t * 58) * 7 * decay;
    rot = Math.sin(t * 42) * 2.8 * decay;
  }

  return (
    <div
      style={{
        position: "absolute",
        opacity,
        transform: `translate(${dx}px, ${dy}px) scale(${scaleEnter}) rotate(${rot}deg)`,
        transformOrigin: "bottom center",
        pointerEvents: "none",
        zIndex: 20,
        ...style,
      }}
    >
      <Img
        src={staticFile(src)}
        style={{
          height,
          width: "auto",
          objectFit: "contain",
          filter:
            "drop-shadow(0 0 2px rgba(255,255,255,0.92)) drop-shadow(0 18px 30px rgba(8,7,11,0.34))",
        }}
      />
    </div>
  );
};

export function pickSubtitleChunk(text: string, progress01: number): string {
  const parts = text
    .split(/(?<=[。！？；：])|(?<=，)/)
    .map((s) => s.trim())
    .filter(Boolean);

  const chunks: string[] = [];
  let buf = "";
  for (const part of parts) {
    if (!buf) buf = part;
    else if ((buf + part).length <= 28) buf += part;
    else {
      chunks.push(buf);
      buf = part;
    }
  }
  if (buf) chunks.push(buf);
  if (chunks.length <= 1) return text;

  const weights = chunks.map((c) => Math.max(4, c.length));
  const total = weights.reduce((a, b) => a + b, 0);
  let target = clamp01(progress01) * total;
  for (let i = 0; i < chunks.length; i++) {
    target -= weights[i];
    if (target <= 0) return chunks[i];
  }
  return chunks[chunks.length - 1];
}
