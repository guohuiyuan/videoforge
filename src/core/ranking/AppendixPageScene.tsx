import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { lerp, springAt } from "../../lib/motion";
import { ZHOUKAN_TOKENS, ZhoukanBackground } from "../stage/ZhoukanBackground";
import type { OssAppendixPage } from "./types";

const FONT_UI =
  '"Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", sans-serif';
const FONT_NUM = '"Arial Rounded MT Bold", "Segoe UI", sans-serif';

export interface AppendixPageSceneProps {
  pageIndex: number;
  totalPages?: number;
  page: OssAppendixPage;
  durationFrames?: number;
}

/**
 * Colorful Zhoukan 4-row Appendix Page (non-scoring OSS gems & closed-source benchmarks):
 * - Warm milk-tea caramel backdrop + cream rounded cards
 * - Real product icons + pure owner/repo (zero github.com) + GitHub update date pill for OSS gems
 * - 18s reading progress bar + zero mascot clutter
 */
export const AppendixPageScene: React.FC<AppendixPageSceneProps> = ({
  pageIndex,
  totalPages = 3,
  page,
  durationFrames = 540,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const isClosed = page.kind === "closed_source";
  const progress = Math.min(1, frame / Math.max(1, durationFrames));

  return (
    <AbsoluteFill style={{ fontFamily: FONT_UI }}>
      <ZhoukanBackground variant="caramel" drift={false} />

      <div
        style={{
          position: "absolute",
          left: 44,
          right: 44,
          top: 24,
          height: 82,
          background: isClosed
            ? "linear-gradient(90deg, #D98212 0%, #F2A516 100%)"
            : "linear-gradient(90deg, #0D7A99 0%, #19A9CC 100%)",
          borderRadius: 18,
          border: "3px solid rgba(255, 246, 224, 0.5)",
          padding: "0 30px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          color: "#FFFFFF",
          boxShadow: "0 8px 22px rgba(64, 38, 14, 0.28)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <span
            style={{
              background: "#FFF9F0",
              color: isClosed ? "#B45309" : "#0C6F8B",
              fontWeight: 900,
              fontSize: 22,
              padding: "5px 18px",
              borderRadius: 999,
              fontFamily: FONT_NUM,
            }}
          >
            附页 {pageIndex + 1} / {totalPages}
          </span>
          <span style={{ fontSize: 33, fontWeight: 900, textShadow: "0 2px 6px rgba(0,0,0,0.2)" }}>
            {page.pageTitle}
          </span>
        </div>
        <span style={{ fontSize: 21, color: "#FFF8EB", fontWeight: 700 }}>{page.subtitle}</span>
      </div>

      <div
        style={{
          position: "absolute",
          left: 44,
          right: 44,
          top: 126,
          bottom: 44,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        {page.items.map((it, idx) => {
          const sp = springAt(t, 0.08 + idx * 0.16, { omega: 16, zeta: 0.74 });
          return (
            <div
              key={it.name}
              style={{
                height: 208,
                background: ZHOUKAN_TOKENS.creamBg,
                borderRadius: 22,
                border: "3px solid #EBD6B9",
                boxShadow: "0 10px 24px rgba(58, 35, 14, 0.24)",
                display: "flex",
                alignItems: "center",
                padding: "0 28px 0 24px",
                gap: 24,
                position: "relative",
                overflow: "hidden",
                transform: `translateX(${lerp(60, 0, sp)}px)`,
                opacity: Math.min(1, sp * 1.4),
              }}
            >
              <div
                style={{
                  width: 138,
                  height: 138,
                  borderRadius: 26,
                  background: "#FFFFFF",
                  border: isClosed ? "3px solid #FAD598" : "3px solid #AEE8F8",
                  boxShadow: "0 8px 18px rgba(79, 51, 26, 0.14)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  padding: 16,
                  boxSizing: "border-box",
                  flexShrink: 0,
                  overflow: "hidden",
                }}
              >
                {it.icon ? (
                  <Img
                    src={staticFile(it.icon)}
                    style={{ width: "100%", height: "100%", objectFit: "contain", borderRadius: 16 }}
                  />
                ) : (
                  <svg width="62" height="62" viewBox="0 0 24 24" fill="none" stroke={isClosed ? "#E59010" : "#1AB5DC"} strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M6 2v14a2 2 0 0 0 2 2h14" />
                    <path d="M18 22V8a2 2 0 0 0-2-2H2" />
                    <circle cx="12" cy="12" r="2.6" fill={isClosed ? "#F5A623" : "#23C9EC"} />
                  </svg>
                )}
              </div>

              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 11, marginBottom: 12, flexWrap: "nowrap", paddingRight: 10 }}>
                  <span style={{ fontSize: 36, fontWeight: 900, color: ZHOUKAN_TOKENS.inkDark, whiteSpace: "nowrap" }}>
                    {it.name}
                  </span>
                  <span
                    style={{
                      background: isClosed ? ZHOUKAN_TOKENS.peachPill : ZHOUKAN_TOKENS.biliCyan,
                      color: isClosed ? ZHOUKAN_TOKENS.inkBrown : "#FFFFFF",
                      fontSize: 19,
                      fontWeight: 900,
                      padding: "5px 15px",
                      borderRadius: 10,
                      fontFamily: FONT_NUM,
                      whiteSpace: "nowrap",
                    }}
                  >
                    {it.repo}
                  </span>
                  <span
                    style={{
                      background: isClosed ? "#FDE7BF" : ZHOUKAN_TOKENS.peachPill,
                      color: ZHOUKAN_TOKENS.inkBrown,
                      fontSize: 18,
                      fontWeight: 800,
                      padding: "5px 14px",
                      borderRadius: 999,
                      fontFamily: FONT_NUM,
                      whiteSpace: "nowrap",
                    }}
                  >
                    {it.badge}
                  </span>
                  {!isClosed && it.updatedAt && (
                    <span
                      style={{
                        background: "#E2F7EE",
                        color: "#0D7A5F",
                        border: "2px solid #96DFC2",
                        fontSize: 18,
                        fontWeight: 900,
                        padding: "3px 14px",
                        borderRadius: 999,
                        fontFamily: FONT_NUM,
                        whiteSpace: "nowrap",
                      }}
                    >
                      GitHub 更新 {it.updatedAt}
                    </span>
                  )}
                </div>
                <div
                  style={{
                    fontSize: 25,
                    fontWeight: 700,
                    color: ZHOUKAN_TOKENS.inkBrown,
                    lineHeight: 1.46,
                    paddingRight: 245,
                  }}
                >
                  {it.note}
                </div>
              </div>

              <div
                style={{
                  position: "absolute",
                  right: 22,
                  bottom: 20,
                  display: "flex",
                  alignItems: "center",
                  gap: 12,
                }}
              >
                <div
                  style={{
                    background: "#8D6A49",
                    color: "#FFF4E0",
                    fontSize: 20,
                    fontWeight: 800,
                    padding: "8px 22px",
                    borderRadius: 999,
                  }}
                >
                  不计入总分
                </div>
                <div
                  style={{
                    width: 96,
                    height: 96,
                    borderRadius: "50%",
                    background: isClosed
                      ? "radial-gradient(circle, #FFD452 0%, #E58C10 100%)"
                      : "radial-gradient(circle, #4CE2FC 0%, #17A8D4 100%)",
                    border: "5px solid #FFFFFF",
                    boxShadow: "0 6px 16px rgba(64, 38, 14, 0.28)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 28,
                    fontWeight: 900,
                    color: "#FFFFFF",
                  }}
                >
                  {isClosed ? "闭源" : "遗珠"}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          position: "absolute",
          left: 44,
          right: 44,
          bottom: 14,
          height: 8,
          borderRadius: 999,
          background: "rgba(58, 35, 14, 0.35)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${progress * 100}%`,
            height: "100%",
            background: isClosed ? ZHOUKAN_TOKENS.gold : ZHOUKAN_TOKENS.biliCyan,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
