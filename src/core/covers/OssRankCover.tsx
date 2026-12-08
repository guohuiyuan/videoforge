import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import type { CoverRatio } from "./ContrastVoxelCover";
import { ZHOUKAN_TOKENS, ZhoukanBackground } from "../stage/ZhoukanBackground";

const FONT_UI =
  '"Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", sans-serif';
const FONT_NUM = '"Arial Rounded MT Bold", "Segoe UI", sans-serif';

export interface OssRankCoverProps {
  ratio: CoverRatio;
  /** Top-left badge text, e.g. "大肥鱼开源榜 #01" */
  badge?: string;
  /** Secondary pill beside badge, e.g. "GitHub × B站 双维算分" */
  formulaTag?: string;
  /** Line 1 of giant headline, e.g. "Snipaste" */
  headlineTop: string;
  /** Line 2 gold-highlighted headline, e.g. "开源平替总榜" */
  headlineAccent: string;
  /** One-line subtitle */
  subtitle: string;
  /** 2–3 high-contrast hook pills (red, green, cream) */
  hookPills: string[];
  /** Bottom candidate tag chips */
  projectTags: string[];
  /** Public relative path to mascot avatar/pose image (default: "pets/avatar.webp") */
  mascotSrc?: string;
}

/**
 * Multi-ratio (16:9 / 4:3 / 3:4 / 9:16) Deep-Teal Zhoukan Cover for 《大肥鱼开源榜》.
 * Strictly zero external domains/URLs (100% Xiaohongshu / Bilibili / Douyin safe).
 */
export const OssRankCover: React.FC<OssRankCoverProps> = ({
  ratio,
  badge = "大肥鱼开源榜 #01",
  formulaTag = "GitHub × B站 双维算分",
  headlineTop,
  headlineAccent,
  subtitle,
  hookPills,
  projectTags,
  mascotSrc = "pets/avatar.webp",
}) => {
  const isVertical = ratio === "3x4" || ratio === "9x16";

  const pillStyles: Array<{ bg: string; color: string }> = [
    { bg: "#FF4D5A", color: "#FFFFFF" },
    { bg: ZHOUKAN_TOKENS.emerald, color: "#053B20" },
    { bg: ZHOUKAN_TOKENS.creamBg, color: ZHOUKAN_TOKENS.inkDark },
  ];

  return (
    <AbsoluteFill style={{ fontFamily: FONT_UI, color: "#FFFFFF" }}>
      <ZhoukanBackground variant="teal" drift={false} />

      <div
        style={{
          position: "absolute",
          right: isVertical ? "50%" : -20,
          bottom: 20,
          transform: isVertical ? "translateX(50%)" : undefined,
          width: 880,
          height: 880,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(255,213,79,0.34) 0%, rgba(35,201,236,0.18) 52%, transparent 72%)",
        }}
      />

      <div
        style={{
          position: "absolute",
          left: isVertical ? 64 : 78,
          right: isVertical ? 64 : undefined,
          top: isVertical ? 82 : 76,
          width: isVertical ? undefined : ratio === "4x3" ? 820 : 1080,
          display: "flex",
          flexDirection: "column",
          gap: isVertical ? 22 : 20,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <span
            style={{
              background: "#FFD54F",
              color: "#3F2100",
              fontWeight: 900,
              fontSize: isVertical ? 32 : 35,
              padding: "8px 26px",
              borderRadius: 14,
              fontFamily: FONT_NUM,
              boxShadow: "0 6px 18px rgba(0,0,0,0.25)",
            }}
          >
            {badge}
          </span>
          <span
            style={{
              background: "rgba(255,255,255,0.18)",
              border: "2px solid rgba(255,255,255,0.4)",
              fontWeight: 800,
              fontSize: isVertical ? 26 : 28,
              padding: "8px 22px",
              borderRadius: 999,
            }}
          >
            {formulaTag}
          </span>
        </div>

        <div
          style={{
            fontSize: isVertical ? 88 : ratio === "4x3" ? 86 : 114,
            fontWeight: 900,
            lineHeight: 1.08,
            letterSpacing: 1,
            textShadow: "0 8px 0 #074457, 0 14px 32px rgba(0,0,0,0.35)",
          }}
        >
          <div>{headlineTop}</div>
          <div style={{ color: "#FFE066" }}>{headlineAccent}</div>
        </div>

        <div style={{ fontSize: isVertical ? 35 : 40, fontWeight: 800, color: "#DDF8FF" }}>
          {subtitle}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 16, marginTop: 10 }}>
          {hookPills.map((text, idx) => {
            const st = pillStyles[idx % pillStyles.length];
            return (
              <div
                key={text}
                style={{
                  background: st.bg,
                  color: st.color,
                  fontSize: isVertical ? 30 : 31,
                  fontWeight: 900,
                  padding: "12px 26px",
                  borderRadius: 16,
                  boxShadow: "0 8px 20px rgba(0,0,0,0.28)",
                }}
              >
                {text}
              </div>
            );
          })}
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, marginTop: 10 }}>
          {projectTags.map((tag) => (
            <span
              key={tag}
              style={{
                background: "rgba(6, 40, 52, 0.85)",
                border: "2px solid rgba(86, 227, 255, 0.55)",
                borderRadius: 999,
                padding: "8px 20px",
                fontSize: isVertical ? 24 : 25,
                fontWeight: 800,
                color: "#E8FBFF",
              }}
            >
              {tag}
            </span>
          ))}
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          right: isVertical ? "50%" : ratio === "4x3" ? 16 : 64,
          bottom: isVertical ? 40 : 62,
          transform: isVertical ? "translateX(50%)" : undefined,
        }}
      >
        <Img
          src={staticFile(mascotSrc)}
          style={{
            height: isVertical ? (ratio === "9x16" ? 760 : 580) : ratio === "4x3" ? 720 : 880,
            width: "auto",
            filter: "drop-shadow(0 18px 36px rgba(0, 0, 0, 0.4))",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
