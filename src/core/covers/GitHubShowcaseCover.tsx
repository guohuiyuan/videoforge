import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { FONT_MONO, FONT_SANS } from "../chrome/TopPixelRunnerBar";
import { type DaFeiYuPose, VoxelDaFeiYuCanvas } from "../characters/VoxelCharacter3D";
import type { CoverRatio } from "./ContrastVoxelCover";

export type GitHubShowcaseCoverProps = {
  ratio: CoverRatio;
  /** High-CTR red/orange ribbon e.g. "11天狂揽 25.8k Stars" */
  kicker: string;
  /** Bold 1-2 line Chinese headline (8-16 chars) */
  headline: string;
  /** Highlighted accent phrase or project badge e.g. "Craft Anything · Rust 开源引擎" */
  accentBadge: string;
  /** 2-3 crisp metric chips e.g. ["Win/Mac/Linux", "314+ 工具", "免费开源"] */
  chips?: string[];
  /** Crisp OBS screenshot path relative to public/ */
  screenshot?: string;
  /** Optional 3D Voxel DaFeiYu mascot in corner */
  showVoxelMascot?: boolean;
  mascotPose?: DaFeiYuPose;
};

/**
 * High-CTR Viral Software / Open-Source Screencast Cover (16:9 / 4:3 / 3:4 / 9:16)
 * Modeled on high-performing GitHub showcase covers — crisp real UI + bold readable typography + optional 3D mascot.
 */
export const GitHubShowcaseCover: React.FC<GitHubShowcaseCoverProps> = ({
  ratio,
  kicker,
  headline,
  accentBadge,
  chips = [],
  screenshot,
  showVoxelMascot = false,
  mascotPose = "shock",
}) => {
  const isWide = ratio === "16x9" || ratio === "4x3";
  const is43 = ratio === "4x3";
  const is916 = ratio === "9x16";

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at 18% 14%, #1E293B 0%, #0A0F1C 62%, #050811 100%)",
        fontFamily: FONT_SANS,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage: "radial-gradient(rgba(148,163,184,0.16) 1.5px, transparent 1.5px)",
          backgroundSize: "40px 40px",
        }}
      />

      <div
        style={{
          position: "relative",
          zIndex: 10,
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: isWide
            ? is43
              ? "50px 56px 46px"
              : "52px 76px 48px"
            : is916
            ? "160px 54px 190px"
            : "56px 54px 52px",
        }}
      >
        <div>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
            <div
              style={{
                display: "inline-block",
                padding: "10px 26px",
                borderRadius: 999,
                background: "linear-gradient(90deg, #DC2626, #EA580C)",
                color: "#FFFFFF",
                fontSize: isWide ? 30 : 28,
                fontWeight: 900,
                boxShadow: "0 12px 32px rgba(220,38,38,0.42)",
              }}
            >
              {kicker}
            </div>

            <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
              {chips.map((c) => (
                <span
                  key={c}
                  style={{
                    padding: "8px 20px",
                    borderRadius: 12,
                    backgroundColor: "rgba(30,41,59,0.88)",
                    border: "1.5px solid rgba(148,163,184,0.28)",
                    color: "#E2E8F0",
                    fontFamily: FONT_MONO,
                    fontSize: isWide ? 24 : 22,
                    fontWeight: 800,
                  }}
                >
                  {c}
                </span>
              ))}
            </div>
          </div>

          <div
            style={{
              marginTop: 22,
              fontSize: isWide ? (is43 ? 88 : 104) : 84,
              fontWeight: 900,
              lineHeight: 1.12,
              color: "#FFFFFF",
              letterSpacing: "-0.02em",
              textShadow: "0 10px 30px rgba(0,0,0,0.6)",
            }}
          >
            {headline}
          </div>

          <div
            style={{
              marginTop: 18,
              display: "inline-block",
              padding: "10px 26px",
              borderRadius: 16,
              backgroundColor: "#FACC15",
              color: "#0F172A",
              fontSize: isWide ? 38 : 34,
              fontWeight: 900,
              boxShadow: "0 14px 36px rgba(250,204,21,0.28)",
            }}
          >
            {accentBadge}
          </div>
        </div>

        {screenshot && (
          <div
            style={{
              flex: 1,
              marginTop: 28,
              borderRadius: 24,
              overflow: "hidden",
              border: "3px solid rgba(148,163,184,0.34)",
              boxShadow: "0 30px 76px rgba(0,0,0,0.62)",
              backgroundColor: "#0F172A",
            }}
          >
            <Img
              src={staticFile(screenshot)}
              style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center top" }}
            />
          </div>
        )}
      </div>

      {showVoxelMascot && (
        <div
          style={{
            position: "absolute",
            right: isWide ? 14 : -12,
            bottom: is916 ? 120 : -16,
            zIndex: 25,
          }}
        >
          <VoxelDaFeiYuCanvas
            pose={mascotPose}
            globalFrame={220}
            facing="left"
            floatProp="star"
            noEntrance
            cameraZ={8.8}
            width={isWide ? 480 : 440}
            height={isWide ? 560 : 500}
          />
        </div>
      )}
    </AbsoluteFill>
  );
};
