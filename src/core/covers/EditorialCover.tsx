import React from "react";
import { AbsoluteFill, Img, staticFile, useVideoConfig } from "remotion";
import { FONT_MONO, FONT_SANS, LOOKS } from "../stage/OneTakeStage";

export interface EditorialCoverProps {
  eyebrow: string;
  cornerBadge: string;
  titleLine1: string;
  titleLine2: string;
  subtitle: string;
  chips: string[];
  spriteSrc?: string;
  sceneImage?: string;
  footerLabel: string;
}

/**
 * Borderless OneTake Cinema-Editorial Poster Cover (16:9 / 4:3 / 3:4)
 * Full-bleed dark velvet cinema artwork + giant sculptural typography + full-body Dafeiyu — ZERO clunky boxes!
 */
export const EditorialCover: React.FC<EditorialCoverProps> = ({
  eyebrow,
  cornerBadge,
  titleLine1,
  titleLine2,
  subtitle,
  chips,
  spriteSrc = "characters/dafeiyu-fullbody/full_director_clap.png",
  sceneImage = "images/ep01/scene_dolly_street.png",
  footerLabel,
}) => {
  const { width, height } = useVideoConfig();
  const isVertical = height > width;
  const is4x3 = !isVertical && width / height < 1.5;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: LOOKS.dusk.ground,
        fontFamily: FONT_SANS,
        overflow: "hidden",
      }}
    >
      {/* Full-Bleed Cinema Backdrop */}
      <Img
        src={staticFile(sceneImage)}
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: "scale(1.06)",
          filter: "brightness(0.58) saturate(1.1)",
        }}
      />

      {/* Editorial Velvety Scrim */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: isVertical
            ? "linear-gradient(180deg, rgba(14,12,20,0.92) 0%, rgba(14,12,20,0.72) 44%, rgba(14,12,20,0.22) 72%, rgba(14,12,20,0.88) 100%)"
            : "linear-gradient(96deg, rgba(14,12,20,0.95) 0%, rgba(14,12,20,0.84) 48%, rgba(14,12,20,0.24) 76%, rgba(14,12,20,0.45) 100%)",
        }}
      />

      {isVertical ? (
        /* 3:4 Vertical Editorial Poster (1080x1440) */
        <div
          style={{
            position: "absolute",
            inset: "86px 64px 86px 64px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 34 }}>
              <span style={{ fontSize: 28, fontWeight: 900, color: LOOKS.dusk.accent2, letterSpacing: "0.06em" }}>
                {eyebrow}
              </span>
              <span style={{ fontSize: 26, fontWeight: 900, fontFamily: FONT_MONO, color: "#efece6" }}>
                {cornerBadge}
              </span>
            </div>

            <div style={{ fontSize: 108, fontWeight: 900, color: "#efece6", lineHeight: 1.1, letterSpacing: "-0.02em" }}>
              {titleLine1}
            </div>
            <div
              style={{
                fontSize: 108,
                fontWeight: 900,
                color: LOOKS.dusk.accent2,
                lineHeight: 1.12,
                letterSpacing: "-0.02em",
                marginTop: 10,
              }}
            >
              {titleLine2}
            </div>
            <div style={{ fontSize: 33, fontWeight: 700, color: "rgba(239,236,230,0.82)", marginTop: 26 }}>
              {subtitle}
            </div>

            <div style={{ width: 140, height: 4, backgroundColor: LOOKS.dusk.accent, marginTop: 34 }} />
            <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 28, maxWidth: 460 }}>
              {chips.map((c) => (
                <div key={c} style={{ fontSize: 30, fontWeight: 800, color: "#efece6", textShadow: "0 4px 16px rgba(0,0,0,0.65)" }}>
                  — {c}
                </div>
              ))}
            </div>
          </div>

          {/* Full-Body Dafeiyu standing naturally in the open lower-right cinema scene */}
          <Img
            src={staticFile(spriteSrc)}
            style={{
              position: "absolute",
              right: -20,
              bottom: 66,
              height: 620,
              width: "auto",
              objectFit: "contain",
              filter: "drop-shadow(0 0 3px rgba(255,255,255,0.92)) drop-shadow(0 24px 36px rgba(0,0,0,0.55))",
            }}
          />

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              paddingTop: 20,
              borderTop: "1.5px solid rgba(239,236,230,0.28)",
            }}
          >
            <span style={{ fontSize: 26, fontWeight: 800, color: "#efece6" }}>{footerLabel}</span>
            <span style={{ fontSize: 22, fontWeight: 700, fontFamily: FONT_MONO, color: LOOKS.dusk.accent2 }}>
              9 CAMERA MOVES
            </span>
          </div>
        </div>
      ) : (
        /* 16:9 & 4:3 Horizontal Cinema Poster */
        <div
          style={{
            position: "absolute",
            inset: is4x3 ? "64px 64px 58px 64px" : "68px 86px 60px 86px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
            <span style={{ fontSize: is4x3 ? 25 : 28, fontWeight: 900, color: LOOKS.dusk.accent2, letterSpacing: "0.06em" }}>
              {eyebrow}
            </span>
            <span style={{ width: 2, height: 22, backgroundColor: "rgba(239,236,230,0.35)" }} />
            <span style={{ fontSize: is4x3 ? 24 : 26, fontWeight: 800, color: "#efece6" }}>
              {cornerBadge}
            </span>
          </div>

          <div style={{ maxWidth: is4x3 ? 860 : 1140, zIndex: 4 }}>
            <div
              style={{
                fontSize: is4x3 ? 92 : 122,
                fontWeight: 900,
                color: "#efece6",
                lineHeight: 1.08,
                letterSpacing: "-0.025em",
                whiteSpace: "nowrap",
              }}
            >
              {titleLine1}
            </div>
            <div
              style={{
                fontSize: is4x3 ? 92 : 122,
                fontWeight: 900,
                color: LOOKS.dusk.accent2,
                lineHeight: 1.1,
                letterSpacing: "-0.025em",
                marginTop: 10,
                whiteSpace: "nowrap",
              }}
            >
              {titleLine2}
            </div>
            <div style={{ fontSize: is4x3 ? 29 : 34, fontWeight: 700, color: "rgba(239,236,230,0.82)", marginTop: 26 }}>
              {subtitle}
            </div>

            <div style={{ display: "flex", gap: 34, marginTop: 36, fontSize: is4x3 ? 23 : 27, fontWeight: 800, color: "#efece6" }}>
              {chips.map((c) => (
                <span key={c} style={{ borderLeft: `3px solid ${LOOKS.dusk.accent}`, paddingLeft: 14 }}>
                  {c}
                </span>
              ))}
            </div>
          </div>

          {/* Full-body clapperboard Dafeiyu standing cleanly on the right open film frame */}
          <Img
            src={staticFile(spriteSrc)}
            style={{
              position: "absolute",
              right: is4x3 ? -12 : 42,
              bottom: 42,
              height: is4x3 ? 640 : 720,
              width: "auto",
              objectFit: "contain",
              filter: "drop-shadow(0 0 3px rgba(255,255,255,0.92)) drop-shadow(0 24px 38px rgba(0,0,0,0.58))",
              zIndex: 3,
            }}
          />

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              paddingTop: 18,
              paddingRight: 200,
              borderTop: "1.5px solid rgba(239,236,230,0.24)",
            }}
          >
            <span style={{ fontSize: 24, fontWeight: 800, color: "#efece6" }}>{footerLabel}</span>
            <span style={{ fontSize: 20, fontWeight: 700, fontFamily: FONT_MONO, color: "rgba(239,236,230,0.68)" }}>
              DOLLY · PUNCH-IN · KEN BURNS · WHIP PAN · PARALLAX
            </span>
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
