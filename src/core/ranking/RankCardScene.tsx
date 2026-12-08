import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { easeOutBack, easeOutCubic, lerp, seg, springAt } from "../../lib/motion";
import type { OssRankCallout, OssRankItem } from "./types";

const FONT_UI =
  '"Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", sans-serif';
const FONT_NUM = '"Arial Rounded MT Bold", "Segoe UI", "Microsoft YaHei UI", sans-serif';
const FONT_MONO = '"Segoe UI", "DIN Alternate", "Microsoft YaHei UI", sans-serif';

const fmt = (n: number) => Math.round(n).toLocaleString("en-US");

/** Exact warm milk-tea caramel & cream palette sampled directly from the Bilibili Zhoukan reference */
const Z = {
  caramel: "#9B7A5A",
  caramelIcon: "#8B6B4C",
  barFill: "#7E5E41",
  cream: "#FFF9F0",
  inkBrown: "#5A3D22",
  inkDark: "#3F2712",
  inkSoft: "#7F5E3F",
  cyan: "#23C9EC",
  emerald: "#29D17D",
  goldTop: "#FFD54F",
  goldBot: "#F2A516",
  peachPill: "#FCE6CE",
  peachText: "#F8D5AE",
  crownGold: "#FFD666",
};

export interface RankCardSceneProps {
  item: OssRankItem;
  durationFrames: number;
  callout?: OssRankCallout;
  isChampion?: boolean;
}

/** Authentic subtle warm caramel icon pattern (TV, Star, Crop, Whale) matching Zhoukan #336/#858 */
const CaramelPattern: React.FC = () => {
  const tile = 160;
  const svg = encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${tile}" height="${tile}" viewBox="0 0 160 160">
      <g fill="${Z.caramelIcon}" opacity="0.55">
        <rect x="16" y="20" width="34" height="24" rx="6"/>
        <path d="M24 13 L30 20 M42 13 L36 20" stroke="${Z.caramelIcon}" stroke-width="3" stroke-linecap="round"/>
        <circle cx="26" cy="32" r="2.6" fill="${Z.caramel}"/>
        <circle cx="40" cy="32" r="2.6" fill="${Z.caramel}"/>
        <polygon points="116,14 121,25 133,26 124,34 127,46 116,39 105,46 108,34 99,26 111,25"/>
        <path d="M24 98 H48 V122 H24 Z" fill="none" stroke="${Z.caramelIcon}" stroke-width="4.5" stroke-dasharray="8 5"/>
        <ellipse cx="116" cy="112" rx="20" ry="12"/>
        <polygon points="133,112 147,101 144,123"/>
      </g>
    </svg>`
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: Z.caramel,
        backgroundImage: `url("data:image/svg+xml,${svg}")`,
        backgroundSize: `${tile}px ${tile}px`,
      }}
    />
  );
};

/** Cute Glossy 3D-Style Circular/TV Zhoukan Metric Icon */
const ZhoukanIcon: React.FC<{ kind: "star" | "fork" | "play" | "fav" | "interact" }> = ({ kind }) => {
  const styles = {
    star: { bg: "linear-gradient(180deg, #FFE66D 0%, #F5A623 100%)", ring: "#FFF5B8" },
    fork: { bg: "linear-gradient(180deg, #A78BFA 0%, #6D28D9 100%)", ring: "#EDE9FE" },
    play: { bg: "linear-gradient(180deg, #56E3FF 0%, #17A8D9 100%)", ring: "#D4F7FF" },
    fav: { bg: "linear-gradient(180deg, #FFD84D 0%, #EB9814 100%)", ring: "#FFF2B2" },
    interact: { bg: "linear-gradient(180deg, #6CE87B 0%, #24B853 100%)", ring: "#D5FBE0" },
  }[kind];

  return (
    <div
      style={{
        width: 48,
        height: 48,
        borderRadius: kind === "play" ? 13 : "50%",
        background: styles.bg,
        border: `3px solid ${styles.ring}`,
        boxShadow: "0 4px 10px rgba(62, 37, 15, 0.28)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        color: "#FFFFFF",
        flexShrink: 0,
      }}
    >
      {kind === "star" && (
        <svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1L12 2z" />
        </svg>
      )}
      {kind === "fork" && (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="18" r="2.8" />
          <circle cx="6.5" cy="6.5" r="2.8" />
          <circle cx="17.5" cy="6.5" r="2.8" />
          <path d="M17.5 9.3v1a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2v-1" />
          <path d="M12 12.3v2.9" />
        </svg>
      )}
      {kind === "play" && (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
          <path d="M7 5l12 7-12 7V5z" />
        </svg>
      )}
      {kind === "fav" && (
        <svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1L12 2z" />
        </svg>
      )}
      {kind === "interact" && (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
          <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />
        </svg>
      )}
    </div>
  );
};

/** Authentic Zhoukan Two-Row Metric Block: Top (Icon + Big Label + Crown Rank), Bottom (Warm Rounded Bar with Big White Number + Peach Multiplier right beside it!) */
const ZhoukanMetricBlock: React.FC<{
  icon: "star" | "fork" | "play" | "fav";
  label: string;
  value: number;
  multiplier: string;
  extraRightTag?: string;
  crownRank?: number;
}> = ({ icon, label, value, multiplier, extraRightTag, crownRank }) => (
  <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
    {/* Top Sub-Row: Icon + Big Label + Mini Crown Rank */}
    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", paddingRight: 4 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <ZhoukanIcon kind={icon} />
        <span
          style={{
            fontSize: 31,
            fontWeight: 900,
            color: "#FFF8EE",
            letterSpacing: 1,
            textShadow: "0 2px 6px rgba(60, 35, 12, 0.28)",
          }}
        >
          {label}
        </span>
      </div>
      {crownRank !== undefined ? (
        <div style={{ display: "flex", alignItems: "center", gap: 6, color: "#F7DFC3", fontSize: 24, fontWeight: 800 }}>
          <span style={{ color: Z.crownGold, fontSize: 22 }}>♛</span>
          <span style={{ fontFamily: FONT_NUM }}>{crownRank}</span>
        </div>
      ) : extraRightTag ? (
        <span style={{ fontSize: 20, fontWeight: 800, color: "#F8DFC0" }}>{extraRightTag}</span>
      ) : null}
    </div>

    {/* Bottom Sub-Row: Full-width Warm Cocoa Pill Bar — Big White Number IMMEDIATELY beside Warm Peach Multiplier! */}
    <div
      style={{
        background: "rgba(116, 84, 54, 0.62)",
        borderRadius: 14,
        padding: "6px 18px 8px",
        display: "flex",
        alignItems: "baseline",
        justifyContent: "space-between",
        boxShadow: "inset 0 2px 5px rgba(55, 34, 15, 0.22)",
      }}
    >
      <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
        <span
          style={{
            fontFamily: FONT_NUM,
            fontSize: 39,
            fontWeight: 900,
            color: "#FFFFFF",
            lineHeight: 1.05,
            letterSpacing: 0.5,
            textShadow: "0 2px 4px rgba(0,0,0,0.22)",
          }}
        >
          {fmt(value)}
        </span>
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 25,
            fontWeight: 800,
            color: Z.peachText,
          }}
        >
          {multiplier}
        </span>
      </div>
      {crownRank !== undefined && extraRightTag && (
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 18,
            fontWeight: 800,
            color: "#FFE38A",
            background: "rgba(62, 37, 15, 0.36)",
            padding: "2px 10px",
            borderRadius: 8,
          }}
        >
          {extraRightTag}
        </span>
      )}
    </div>
  </div>
);

/**
 * v4 Authentic Bilibili Zhoukan Reference Style (Faithful to uploaded screenshot):
 * - Warm milk-tea caramel right sidebar (#9B7A5A) with hanging rod shield, ornate 3-star golden ribbon total score,
 *   and 5 HUGE chunky two-row Zhoukan metric blocks filling 100% of the sidebar height (zero gap between label & number!).
 * - Left side: full-bleed warm cream (#FFF9F0) + giant 16:9 clip + iconic Cyan/Peach/Right-Edge capsule bar +
 *   Real Product Icon + GitHub update date + Bilibili publish date + rich 2-line structured intro!
 * - Zero mascot on the scoring panel (大肥鱼 only on OP / Interstitials / ED).
 */
export const RankCardScene: React.FC<RankCardSceneProps> = ({
  item,
  durationFrames,
  callout,
  isChampion = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const leadFrames = isChampion ? fps : 0;
  const f = Math.max(0, frame - leadFrames);
  const t = f / fps;

  const ribbonSp = springAt(t, 0.04, { omega: 15, zeta: 0.66 });
  const scoreProgress = easeOutCubic(seg(t, 0.14, 0.88));
  const animatedTotal = Math.round(item.scores.total * scoreProgress);
  const cardIn = easeOutCubic(seg(t, 0.0, 0.3));
  const calloutSp = springAt(t, 1.0, { omega: 16, zeta: 0.7 });

  const isTop3 = item.rank <= 3;
  const isSpecial = item.sourceTag === "本期种子" || item.sourceTag === "评论区推荐";

  const shieldGrad = isTop3
    ? "linear-gradient(180deg, #FFD84D 0%, #EF9B0F 100%)"
    : isSpecial
      ? "linear-gradient(180deg, #3BE693 0%, #1DB86B 100%)"
      : "linear-gradient(180deg, #2FD4F6 0%, #18B7DF 100%)";

  const rightPillColor = isTop3 ? "#F2A516" : isSpecial ? Z.emerald : Z.cyan;
  const clipProgress = Math.min(1, f / Math.max(1, durationFrames - leadFrames));

  const corrGTag = item.multipliers.corrG < 0.999 ? `修正G ×${item.multipliers.corrG.toFixed(3)}` : undefined;
  const corrALabel = `×${item.multipliers.corrA < 0.999 ? item.multipliers.corrA.toFixed(3) : "1.00"}`;

  return (
    <AbsoluteFill style={{ backgroundColor: Z.cream, fontFamily: FONT_UI }}>
      {/* LEFT MAIN AREA (1436px wide, warm Zhoukan cream #FFF9F0 — full-bleed, no double borders!) */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: 1436,
          height: 1080,
          backgroundColor: Z.cream,
          boxSizing: "border-box",
          opacity: cardIn,
        }}
      >
        {/* Top 16:9 Highlight Video Window (huge 1396x785, crisp tight Zhoukan margins) */}
        <div
          style={{
            position: "absolute",
            left: 20,
            top: 18,
            width: 1396,
            height: 785,
            borderRadius: 10,
            overflow: "hidden",
            backgroundColor: "#0F172A",
            boxShadow: "0 8px 24px rgba(90, 61, 34, 0.22)",
            border: isTop3 ? "3.5px solid #F2A516" : "2px solid #D9C3A5",
          }}
        >
          <Sequence from={leadFrames}>
            <OffthreadVideo
              src={staticFile(item.clipFile)}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
              volume={1.0}
            />
          </Sequence>

          {/* Top-left Fair-Use Source Badge */}
          <div
            style={{
              position: "absolute",
              left: 16,
              top: 14,
              background: "rgba(20, 14, 10, 0.78)",
              border: "1.5px solid rgba(255, 240, 215, 0.28)",
              color: "#FFF9F0",
              padding: "6px 16px",
              borderRadius: 999,
              fontSize: 18,
              fontWeight: 700,
              display: "flex",
              alignItems: "center",
              gap: 8,
            }}
          >
            <span style={{ color: "#56E3FF" }}>B站原片</span>
            <span>@{item.bili.author}</span>
            <span style={{ opacity: 0.5 }}>·</span>
            <span style={{ fontFamily: FONT_MONO, color: "#FFE066" }}>{item.bili.bvid}</span>
            {item.bili.pubDate && (
              <>
                <span style={{ opacity: 0.5 }}>·</span>
                <span style={{ fontFamily: FONT_MONO, color: "#E2F4FF" }}>
                  {item.bili.pubDate.slice(0, 10)}
                </span>
              </>
            )}
          </div>

          {callout && (
            <div
              style={{
                position: "absolute",
                right: 16,
                top: 14,
                background: isChampion
                  ? "linear-gradient(135deg, #FFD54F 0%, #EE9B0E 100%)"
                  : "linear-gradient(135deg, #FF5E62 0%, #D92B4B 100%)",
                color: isChampion ? "#4A2700" : "#FFFFFF",
                padding: "7px 20px",
                borderRadius: 999,
                fontSize: 20,
                fontWeight: 900,
                boxShadow: "0 6px 18px rgba(0,0,0,0.28)",
                transform: `scale(${lerp(0.8, 1, calloutSp)})`,
                opacity: Math.min(1, calloutSp * 1.4),
              }}
            >
              🔥 {callout.text}
            </div>
          )}

          {/* Bottom Progress Strip */}
          <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 6, background: "rgba(0,0,0,0.38)" }}>
            <div style={{ width: `${clipProgress * 100}%`, height: "100%", background: isTop3 ? "#FFD54F" : Z.cyan }} />
          </div>
        </div>

        {/* ICONIC ZHOUKAN CAPSULE ROW (y=818): Cyan Repo + Lang + GH Update Date + B站 Video Publish Date + Right Pill! */}
        <div
          style={{
            position: "absolute",
            left: 20,
            right: 0,
            top: 818,
            height: 46,
            display: "flex",
            alignItems: "center",
            gap: 12,
          }}
        >
          {/* Left Cyan Pill */}
          <div
            style={{
              background: Z.cyan,
              color: "#FFFFFF",
              fontFamily: FONT_MONO,
              fontSize: 20,
              fontWeight: 900,
              padding: "7px 18px",
              borderRadius: 12,
              whiteSpace: "nowrap",
              boxShadow: "0 3px 8px rgba(35, 201, 236, 0.28)",
            }}
          >
            {item.repo}
          </div>

          {/* Middle Peach Pill 1 (Lang + License) */}
          <div
            style={{
              background: Z.peachPill,
              color: Z.inkBrown,
              fontSize: 19,
              fontWeight: 800,
              padding: "7px 16px",
              borderRadius: 12,
              whiteSpace: "nowrap",
            }}
          >
            {item.lang} · {item.license}
          </div>

          {/* Middle Peach Pill 2 (GitHub Recent Update Date) */}
          <div
            style={{
              background: Z.peachPill,
              color: Z.inkBrown,
              fontFamily: FONT_MONO,
              fontSize: 19,
              fontWeight: 800,
              padding: "7px 16px",
              borderRadius: 12,
              whiteSpace: "nowrap",
            }}
          >
            GH更新 {item.updatedAt ?? "2026-12"}
          </div>

          {/* Middle Peach Pill 3 (Prominent Bilibili Video Publish Date — exact Zhoukan position!) */}
          {item.bili.pubDate && (
            <div
              style={{
                background: "#FCE0E8",
                color: "#9F1D48",
                fontFamily: FONT_MONO,
                fontSize: 19,
                fontWeight: 800,
                padding: "7px 16px",
                borderRadius: 12,
                whiteSpace: "nowrap",
              }}
            >
              视频 {item.bili.pubDate}
            </div>
          )}

          {/* Right Half-Rounded Pill connected seamlessly to Right Caramel Rail */}
          <div
            style={{
              marginLeft: "auto",
              background: rightPillColor,
              color: "#FFFFFF",
              fontSize: 21,
              fontWeight: 900,
              padding: "8px 24px 8px 28px",
              borderTopLeftRadius: 999,
              borderBottomLeftRadius: 999,
              whiteSpace: "nowrap",
              letterSpacing: 1,
            }}
          >
            {isTop3 ? `TOP ${item.rank} · 开源殿堂` : item.sourceTag}
          </div>
        </div>

        {/* BOTTOM CREAM INTRO ZONE (y=878..1068): Real Product Icon + Rich Editorial Description + Bilibili Date */}
        <div
          style={{
            position: "absolute",
            left: 22,
            right: 22,
            top: 880,
            bottom: 16,
            display: "flex",
            alignItems: "center",
            gap: 22,
          }}
        >
          {/* Real Product Icon (tactile warm rounded-square card) */}
          <div
            style={{
              width: 128,
              height: 128,
              borderRadius: 26,
              background: "#FFFFFF",
              border: "3px solid #EBD7BE",
              boxShadow: "0 8px 20px rgba(90, 61, 34, 0.14)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              padding: 14,
              boxSizing: "border-box",
              flexShrink: 0,
              overflow: "hidden",
            }}
          >
            {item.icon ? (
              <Img
                src={staticFile(item.icon)}
                style={{ width: "100%", height: "100%", objectFit: "contain", borderRadius: 14 }}
              />
            ) : (
              <span style={{ fontSize: 44, fontWeight: 900, color: Z.inkBrown }}>{item.name.slice(0, 2)}</span>
            )}
          </div>

          {/* Structured Rich Editorial Info */}
          <div
            style={{
              flex: 1,
              minWidth: 0,
              height: "100%",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              padding: "2px 0",
            }}
          >
            {/* Title + Capability Micro-Chips */}
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <span
                style={{
                  fontSize: 42,
                  fontWeight: 900,
                  color: Z.inkDark,
                  lineHeight: 1.05,
                  whiteSpace: "nowrap",
                }}
              >
                {item.name}
              </span>
              <div style={{ display: "flex", gap: 8, overflow: "hidden" }}>
                {item.features.slice(0, 4).map((ft) => (
                  <span
                    key={ft}
                    style={{
                      background: "#F5E4CE",
                      color: Z.inkBrown,
                      border: "1.5px solid #E2C6A3",
                      borderRadius: 9,
                      padding: "4px 12px",
                      fontSize: 18,
                      fontWeight: 800,
                      whiteSpace: "nowrap",
                    }}
                  >
                    {ft}
                  </span>
                ))}
              </div>
            </div>

            {/* Rich 2-Line Description (clean warm brown ink, zero clutter) */}
            <div
              style={{
                fontSize: 23,
                fontWeight: 700,
                color: Z.inkBrown,
                lineHeight: 1.44,
              }}
            >
              {item.detail}
            </div>

            {/* Bilibili Video Attribution + Exact Publish Date (Zhoukan style) */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                fontSize: 20,
                fontWeight: 700,
                color: Z.inkSoft,
                whiteSpace: "nowrap",
                overflow: "hidden",
              }}
            >
              <span
                style={{
                  background: "#FB7299",
                  color: "#FFFFFF",
                  fontSize: 16,
                  fontWeight: 900,
                  padding: "3px 11px",
                  borderRadius: 7,
                  flexShrink: 0,
                }}
              >
                最高播投稿
              </span>
              <span style={{ color: Z.inkDark, fontWeight: 900, flexShrink: 0 }}>
                {item.bili.author}
              </span>
              {item.bili.pubDate && (
                <span
                  style={{
                    background: Z.peachPill,
                    color: Z.inkBrown,
                    fontFamily: FONT_MONO,
                    fontSize: 17,
                    fontWeight: 800,
                    padding: "2px 11px",
                    borderRadius: 7,
                    flexShrink: 0,
                  }}
                >
                  {item.bili.pubDate}
                </span>
              )}
              <span style={{ opacity: 0.45 }}>·</span>
              <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>
                {item.bili.title}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* RIGHT CARAMEL SCORING SIDEBAR (484px wide): EXACT ZHOUKAN WARMTH + BIG CHUNKY FULL-HEIGHT METRICS! */}
      <div
        style={{
          position: "absolute",
          right: 0,
          top: 0,
          width: 484,
          height: 1080,
          overflow: "hidden",
          boxShadow: "-6px 0 22px rgba(72, 46, 20, 0.24)",
        }}
      >
        <CaramelPattern />

        <div
          style={{
            position: "relative",
            height: "100%",
            boxSizing: "border-box",
            padding: "0 26px 22px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          {/* 1. Authentic Hanging Shield with Top Gold Curtain Rod & Rings */}
          <div
            style={{
              position: "relative",
              width: 312,
              height: 212,
              margin: "0 auto",
              transform: `translateY(${lerp(-160, 0, ribbonSp)}px)`,
              flexShrink: 0,
            }}
          >
            {/* Decorative Gold Rod Ears on left/right */}
            <div style={{ position: "absolute", left: -24, top: 8, width: 22, height: 8, borderRadius: 4, background: "#FFE17D" }} />
            <div style={{ position: "absolute", right: -24, top: 8, width: 22, height: 8, borderRadius: 4, background: "#FFE17D" }} />

            <div
              style={{
                width: "100%",
                height: "100%",
                background: shieldGrad,
                borderBottomLeftRadius: 156,
                borderBottomRightRadius: 156,
                border: "5px solid #FFE88E",
                borderTop: "none",
                boxShadow: "0 10px 22px rgba(64, 38, 14, 0.34)",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                color: "#FFFFFF",
              }}
            >
              <div
                style={{
                  fontFamily: FONT_NUM,
                  fontSize: 118,
                  fontWeight: 900,
                  lineHeight: 0.9,
                  textShadow: "0 5px 12px rgba(0,0,0,0.22)",
                }}
              >
                {item.rank}
              </div>
              <div
                style={{
                  marginTop: 8,
                  fontSize: 22,
                  fontWeight: 900,
                  color: "#FFFFFF",
                  background: "rgba(0,0,0,0.16)",
                  padding: "3px 20px",
                  borderRadius: 999,
                  letterSpacing: 1,
                }}
              >
                {isTop3 ? `TOP ${item.rank} 殿堂` : item.sourceTag}
              </div>
            </div>
          </div>

          {/* 2. Authentic Ornate 3-Star Golden Ribbon Total Score Banner */}
          <div style={{ position: "relative", textAlign: "center", marginTop: -4 }}>
            {/* 3 Little Golden Stars on Top */}
            <div style={{ display: "flex", justifyContent: "center", alignItems: "flex-end", gap: 6, marginBottom: -6 }}>
              <span style={{ color: "#FFE88E", fontSize: 18, textShadow: "0 2px 4px rgba(0,0,0,0.3)" }}>★</span>
              <span style={{ color: "#FFF2B2", fontSize: 26, textShadow: "0 2px 5px rgba(0,0,0,0.3)" }}>★</span>
              <span style={{ color: "#FFE88E", fontSize: 18, textShadow: "0 2px 4px rgba(0,0,0,0.3)" }}>★</span>
            </div>

            {/* Ribbon Body with Decorative Side Ears */}
            <div style={{ position: "relative", margin: "0 8px" }}>
              {/* Left & Right Ribbon Tails */}
              <div
                style={{
                  position: "absolute",
                  left: -14,
                  top: 26,
                  width: 30,
                  height: 36,
                  background: "#E89C16",
                  borderRadius: 8,
                  transform: "skewY(-18deg)",
                  border: "3px solid #FFF0AE",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  right: -14,
                  top: 26,
                  width: 30,
                  height: 36,
                  background: "#E89C16",
                  borderRadius: 8,
                  transform: "skewY(18deg)",
                  border: "3px solid #FFF0AE",
                }}
              />
              <div
                style={{
                  position: "relative",
                  background: "linear-gradient(180deg, #FFD859 0%, #F19F14 100%)",
                  border: "4px solid #FFF1B8",
                  borderRadius: 22,
                  padding: "6px 14px 10px",
                  boxShadow: "0 8px 18px rgba(64, 38, 14, 0.34)",
                }}
              >
                <div style={{ fontSize: 22, fontWeight: 900, color: "#FFFCE8", letterSpacing: 6 }}>
                  总分
                </div>
                <div
                  style={{
                    fontFamily: FONT_NUM,
                    fontSize: 58,
                    fontWeight: 900,
                    lineHeight: 1.02,
                    color: "#FFFFFF",
                    textShadow: "0 4px 10px rgba(130, 68, 0, 0.45)",
                  }}
                >
                  {fmt(animatedTotal)}
                </div>
              </div>
            </div>
          </div>

          {/* 3. FIVE HUGE CHUNKY ZHOUKAN METRIC BLOCKS (Filling 100% of Remaining Height — ZERO Gap!) */}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <ZhoukanMetricBlock
              icon="star"
              label="GitHub Star"
              value={item.stars}
              multiplier={`×${item.multipliers.star}`}
              crownRank={item.subRanks.star}
              extraRightTag={corrGTag}
            />

            <ZhoukanMetricBlock
              icon="fork"
              label="GitHub Fork"
              value={item.forks}
              multiplier={`×${item.multipliers.fork}`}
              extraRightTag={`GH分 ${fmt(item.scores.github)}`}
            />

            <ZhoukanMetricBlock
              icon="play"
              label="B站播放"
              value={item.bili.view}
              multiplier={corrALabel}
              crownRank={item.subRanks.view}
            />

            <ZhoukanMetricBlock
              icon="fav"
              label="B站收藏"
              value={item.bili.favorite}
              multiplier={`×${item.multipliers.favorite}`}
              crownRank={item.subRanks.favorite}
            />

            {/* Block 5: Bilibili Like / Coin / Reply / Share Compact Two-Line Warm Bar */}
            <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", paddingRight: 4 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <ZhoukanIcon kind="interact" />
                  <span
                    style={{
                      fontSize: 30,
                      fontWeight: 900,
                      color: "#FFF8EE",
                      textShadow: "0 2px 6px rgba(60, 35, 12, 0.28)",
                    }}
                  >
                    赞·币·评·享
                  </span>
                </div>
                <span style={{ fontSize: 20, fontWeight: 800, color: "#F8DFC0" }}>
                  B站分 {fmt(item.scores.bilibili)}
                </span>
              </div>

              <div
                style={{
                  background: "rgba(116, 84, 54, 0.62)",
                  borderRadius: 14,
                  padding: "10px 16px",
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr",
                  rowGap: 6,
                  columnGap: 14,
                  boxShadow: "inset 0 2px 5px rgba(55, 34, 15, 0.22)",
                }}
              >
                <div style={{ display: "flex", alignItems: "baseline", gap: 6 }}>
                  <span style={{ fontSize: 19, color: "#FFE6C7", fontWeight: 800 }}>赞</span>
                  <span style={{ fontFamily: FONT_NUM, fontSize: 26, fontWeight: 900, color: "#FFFFFF" }}>
                    {fmt(item.bili.like)}
                  </span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 800, color: Z.peachText }}>×10</span>
                </div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 6 }}>
                  <span style={{ fontSize: 19, color: "#FFE6C7", fontWeight: 800 }}>币</span>
                  <span style={{ fontFamily: FONT_NUM, fontSize: 26, fontWeight: 900, color: "#FFFFFF" }}>
                    {fmt(item.bili.coin)}
                  </span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 800, color: Z.peachText }}>×20</span>
                </div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 6 }}>
                  <span style={{ fontSize: 19, color: "#FFE6C7", fontWeight: 800 }}>评</span>
                  <span style={{ fontFamily: FONT_NUM, fontSize: 26, fontWeight: 900, color: "#FFFFFF" }}>
                    {fmt(item.bili.reply)}
                  </span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 800, color: Z.peachText }}>×30</span>
                </div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 6 }}>
                  <span style={{ fontSize: 19, color: "#FFE6C7", fontWeight: 800 }}>享</span>
                  <span style={{ fontFamily: FONT_NUM, fontSize: 26, fontWeight: 900, color: "#FFFFFF" }}>
                    {fmt(item.bili.share)}
                  </span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 17, fontWeight: 800, color: Z.peachText }}>×20</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Champion 1.0s Dramatic Reveal Lead-in */}
      {isChampion && frame < leadFrames && (
        <AbsoluteFill
          style={{
            background: "radial-gradient(circle, #2A1908 0%, #0F0903 100%)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            color: "#FFD54F",
            opacity: 1 - easeOutCubic(seg(frame / fps, 0.78, 1.0)),
          }}
        >
          <div
            style={{
              fontFamily: FONT_NUM,
              fontSize: 168,
              fontWeight: 900,
              letterSpacing: 10,
              transform: `scale(${easeOutBack(seg(frame / fps, 0, 0.45))})`,
              textShadow: "0 0 48px rgba(255, 213, 79, 0.65)",
            }}
          >
            NO.1
          </div>
          <div style={{ fontSize: 40, fontWeight: 800, color: "#FFF9F0", marginTop: 12, letterSpacing: 6 }}>
            本期 Snipaste 开源替代榜冠军揭晓
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
