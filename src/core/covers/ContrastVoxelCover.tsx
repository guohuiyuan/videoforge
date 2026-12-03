import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { FONT_MONO, FONT_SANS } from "../chrome/TopPixelRunnerBar";
import { type DaFeiYuPose, VoxelDaFeiYuCanvas } from "../characters/VoxelCharacter3D";

export type CoverRatio = "16x9" | "4x3" | "3x4" | "9x16";

export interface ContrastCardSpec {
  image?: string;
  label: string;
  metric: string;
}

export type ContrastVoxelCoverProps = {
  ratio: CoverRatio;
  eyebrow: string;
  titleLine1: string;
  titleLine2: string;
  leftCard: ContrastCardSpec;
  rightCard: ContrastCardSpec;
  steps?: Array<{ num: string; text: string; shortText?: string }>;
  pose?: DaFeiYuPose;
  floatProp?: "question" | "star" | "bulb" | "coin" | "none";
};

/**
 * Parameterized Multi-Ratio High-CTR Cover with 3D Voxel Character (16:9 / 4:3 / 3:4 / 9:16)
 */
export const ContrastVoxelCover: React.FC<ContrastVoxelCoverProps> = ({
  ratio,
  eyebrow,
  titleLine1,
  titleLine2,
  leftCard,
  rightCard,
  steps = [],
  pose = "thinking",
  floatProp = "question",
}) => {
  const isWide = ratio === "16x9" || ratio === "4x3";

  if (isWide) {
    const is43 = ratio === "4x3";
    return (
      <AbsoluteFill
        style={{
          background: "linear-gradient(135deg, #F5F4F0 0%, #EAF2FF 55%, #DFDAFA 100%)",
          fontFamily: FONT_SANS,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundImage: "radial-gradient(rgba(15, 23, 42, 0.11) 1.6px, transparent 1.6px)",
            backgroundSize: "42px 42px",
          }}
        />

        <div
          style={{
            position: "absolute",
            left: is43 ? 68 : 96,
            top: is43 ? 96 : 112,
            width: is43 ? 740 : 940,
            zIndex: 20,
          }}
        >
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              padding: "10px 26px",
              borderRadius: 999,
              backgroundColor: "#0F172A",
              color: "#FACC15",
              fontSize: is43 ? 28 : 32,
              fontWeight: 900,
              letterSpacing: "0.06em",
            }}
          >
            {eyebrow}
          </div>

          <div
            style={{
              marginTop: 28,
              fontSize: is43 ? 104 : 124,
              fontWeight: 900,
              lineHeight: 1.08,
              color: "#0F172A",
              letterSpacing: "-0.03em",
            }}
          >
            {titleLine1}
          </div>

          <div
            style={{
              marginTop: 18,
              display: "inline-block",
              padding: "12px 30px",
              borderRadius: 24,
              backgroundColor: "#2563EB",
              color: "#FFFFFF",
              fontSize: is43 ? 88 : 108,
              fontWeight: 900,
              lineHeight: 1.12,
              boxShadow: "0 20px 50px rgba(37, 99, 235, 0.32)",
            }}
          >
            {titleLine2}
          </div>

          <div style={{ display: "flex", gap: 22, marginTop: 48, alignItems: "center" }}>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 18,
                padding: "16px 24px",
                borderRadius: 24,
                backgroundColor: "#FFFFFF",
                boxShadow: "0 18px 40px rgba(15,23,42,0.12)",
                border: "2.5px solid #DC2626",
              }}
            >
              {leftCard.image && (
                <div style={{ width: 92, height: 92, borderRadius: 16, overflow: "hidden" }}>
                  <Img
                    src={staticFile(leftCard.image)}
                    style={{ width: "100%", height: "100%", objectFit: "cover", filter: "saturate(0.75)" }}
                  />
                </div>
              )}
              <div>
                <div style={{ fontSize: 22, fontWeight: 800, color: "#64748B" }}>{leftCard.label}</div>
                <div style={{ fontFamily: FONT_MONO, fontSize: 48, fontWeight: 900, color: "#DC2626" }}>
                  {leftCard.metric}
                </div>
              </div>
            </div>

            <div style={{ fontSize: 48, fontWeight: 900, color: "#0F172A" }}>→</div>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 18,
                padding: "16px 24px",
                borderRadius: 24,
                backgroundColor: "#0F172A",
                boxShadow: "0 20px 44px rgba(15,23,42,0.22)",
                border: "2.5px solid #FACC15",
              }}
            >
              {rightCard.image && (
                <div style={{ width: 92, height: 92, borderRadius: 16, overflow: "hidden" }}>
                  <Img
                    src={staticFile(rightCard.image)}
                    style={{ width: "100%", height: "100%", objectFit: "cover" }}
                  />
                </div>
              )}
              <div>
                <div style={{ fontSize: 22, fontWeight: 800, color: "#94A3B8" }}>{rightCard.label}</div>
                <div style={{ fontFamily: FONT_MONO, fontSize: 48, fontWeight: 900, color: "#FACC15" }}>
                  {rightCard.metric}
                </div>
              </div>
            </div>
          </div>

          {steps.length > 0 && (
            <div style={{ display: "flex", gap: 14, marginTop: 40, flexWrap: "wrap" }}>
              {steps.map((s) => (
                <span
                  key={s.num}
                  style={{
                    padding: "10px 22px",
                    borderRadius: 14,
                    backgroundColor: "rgba(255,255,255,0.92)",
                    border: "1.5px solid rgba(15,23,42,0.12)",
                    fontSize: 26,
                    fontWeight: 900,
                    color: "#0F172A",
                  }}
                >
                  {s.num} {s.shortText ?? s.text}
                </span>
              ))}
            </div>
          )}
        </div>

        <div
          style={{
            position: "absolute",
            right: is43 ? -10 : 32,
            bottom: -20,
            zIndex: 18,
          }}
        >
          <VoxelDaFeiYuCanvas
            pose={pose}
            globalFrame={220}
            facing="left"
            floatProp={floatProp}
            noEntrance
            cameraZ={is43 ? 8.8 : 8.2}
            width={is43 ? 680 : 880}
            height={is43 ? 920 : 1060}
          />
        </div>
      </AbsoluteFill>
    );
  }

  const is916 = ratio === "9x16";
  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(180deg, #F5F4F0 0%, #EAF3FE 54%, #DDD6FE 100%)",
        fontFamily: FONT_SANS,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage: "radial-gradient(rgba(15, 23, 42, 0.11) 1.6px, transparent 1.6px)",
          backgroundSize: "42px 42px",
        }}
      />

      <div
        style={{
          position: "absolute",
          top: is916 ? 170 : 62,
          left: 56,
          right: 56,
          textAlign: "center",
          zIndex: 20,
        }}
      >
        <div
          style={{
            display: "inline-block",
            padding: "10px 28px",
            borderRadius: 999,
            backgroundColor: "#0F172A",
            color: "#FACC15",
            fontSize: 28,
            fontWeight: 900,
            letterSpacing: "0.06em",
          }}
        >
          {eyebrow}
        </div>
        <div
          style={{
            marginTop: 26,
            fontSize: 94,
            fontWeight: 900,
            color: "#0F172A",
            lineHeight: 1.1,
            letterSpacing: "-0.03em",
          }}
        >
          {titleLine1}
        </div>
        <div
          style={{
            marginTop: 14,
            display: "inline-block",
            padding: "10px 28px",
            borderRadius: 22,
            backgroundColor: "#2563EB",
            color: "#FFFFFF",
            fontSize: 88,
            fontWeight: 900,
            lineHeight: 1.14,
            boxShadow: "0 18px 46px rgba(37, 99, 235, 0.30)",
          }}
        >
          {titleLine2}
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          top: is916 ? 580 : 410,
          left: 54,
          right: 54,
          display: "flex",
          gap: 24,
          zIndex: 20,
        }}
      >
        <div
          style={{
            flex: 1,
            borderRadius: 28,
            overflow: "hidden",
            backgroundColor: "#FFFFFF",
            border: "3px solid #DC2626",
            boxShadow: "0 20px 44px rgba(15,23,42,0.14)",
            transform: "perspective(1000px) rotateY(7deg)",
          }}
        >
          {leftCard.image && (
            <div style={{ height: is916 ? 320 : 225, overflow: "hidden" }}>
              <Img
                src={staticFile(leftCard.image)}
                style={{ width: "100%", height: "100%", objectFit: "cover", filter: "saturate(0.75)" }}
              />
            </div>
          )}
          <div style={{ padding: "14px 14px", textAlign: "center" }}>
            <div style={{ fontSize: 22, fontWeight: 700, color: "#64748B" }}>{leftCard.label}</div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 50, fontWeight: 900, color: "#DC2626" }}>
              {leftCard.metric}
            </div>
          </div>
        </div>

        <div
          style={{
            flex: 1,
            borderRadius: 28,
            overflow: "hidden",
            backgroundColor: "#0F172A",
            border: "3px solid #FACC15",
            boxShadow: "0 22px 48px rgba(15,23,42,0.22)",
            transform: "perspective(1000px) rotateY(-7deg)",
          }}
        >
          {rightCard.image && (
            <div style={{ height: is916 ? 320 : 225, overflow: "hidden" }}>
              <Img
                src={staticFile(rightCard.image)}
                style={{ width: "100%", height: "100%", objectFit: "cover" }}
              />
            </div>
          )}
          <div style={{ padding: "14px 14px", textAlign: "center" }}>
            <div style={{ fontSize: 22, fontWeight: 700, color: "#94A3B8" }}>{rightCard.label}</div>
            <div style={{ fontFamily: FONT_MONO, fontSize: 50, fontWeight: 900, color: "#FACC15" }}>
              {rightCard.metric}
            </div>
          </div>
        </div>
      </div>

      {steps.length > 0 && (
        <div
          style={{
            position: "absolute",
            bottom: is916 ? 210 : 54,
            left: 56,
            width: 470,
            display: "flex",
            flexDirection: "column",
            gap: 14,
            zIndex: 22,
          }}
        >
          {steps.map((it) => (
            <div
              key={it.num}
              style={{
                padding: "14px 22px",
                borderRadius: 16,
                backgroundColor: "rgba(255,255,255,0.92)",
                boxShadow: "0 10px 24px rgba(15,23,42,0.09)",
                display: "flex",
                alignItems: "center",
                gap: 14,
              }}
            >
              <span style={{ fontFamily: FONT_MONO, fontSize: 24, fontWeight: 900, color: "#2563EB" }}>
                {it.num}
              </span>
              <span style={{ fontSize: 28, fontWeight: 900, color: "#0F172A" }}>{it.text}</span>
            </div>
          ))}
        </div>
      )}

      <div
        style={{
          position: "absolute",
          right: is916 ? -16 : -10,
          bottom: is916 ? 130 : -14,
          zIndex: 22,
        }}
      >
        <VoxelDaFeiYuCanvas
          pose={pose}
          globalFrame={220}
          facing="left"
          floatProp={floatProp}
          noEntrance
          cameraZ={is916 ? 8.8 : 9.4}
          width={is916 ? 540 : 500}
          height={is916 ? 630 : 560}
        />
      </div>
    </AbsoluteFill>
  );
};
