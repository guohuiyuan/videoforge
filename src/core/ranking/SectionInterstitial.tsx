import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { easeOutBack, easeOutCubic, lerp, seg, springAt } from "../../lib/motion";
import { AboutmePetSprite, type AboutmePetSlug } from "../characters/AboutmePetSprite";
import { ZHOUKAN_TOKENS, ZhoukanBackground } from "../stage/ZhoukanBackground";
import { RankVoSubtitleBar } from "./RankOpEdScenes";
import type { OssRankVoBeat } from "./types";

const FONT_UI =
  '"Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", sans-serif';
const FONT_NUM = '"Arial Rounded MT Bold", "Segoe UI", "Microsoft YaHei UI", sans-serif';

export interface SectionInterstitialProps {
  brandTitle?: string;
  issue: string;
  domainSubtitle: string;
  rangeText: string;
  title: string;
  subtitle: string;
  highlights?: string[];
  pet: AboutmePetSlug | (string & {});
  accent: "cyan" | "gold" | "emerald";
  voBeat: OssRankVoBeat;
  /** Public relative path to VO mp3 (e.g. "audio/vo/beat_03.mp3") */
  voSrc: string;
  durationFrames: number;
  speakerName?: string;
}

/**
 * Colorful Authentic Zhoukan Section Interstitial:
 * Deep Ocean Teal backdrop + Giant Cyan/Emerald/Gold Circle + Diagonal Slashes +
 * Upper-Right Warm Cream Highlight Card + Enlarged aboutme-pets Mascot!
 */
export const SectionInterstitial: React.FC<SectionInterstitialProps> = ({
  brandTitle = "大肥鱼开源榜",
  issue,
  domainSubtitle,
  rangeText,
  title,
  subtitle,
  highlights,
  pet,
  accent,
  voBeat,
  voSrc,
  durationFrames,
  speakerName = "大肥鱼",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const durSec = durationFrames / fps;

  const circleSp = springAt(t, 0.05, { omega: 15, zeta: 0.68 });
  const cardSp = springAt(t, 0.16, { omega: 15, zeta: 0.72 });
  const textIn = easeOutCubic(seg(t, 0.16, 0.52));
  const petIn = easeOutBack(seg(t, 0.08, 0.5));

  const circleGrad =
    accent === "gold"
      ? "radial-gradient(circle at 35% 30%, #FFE67D 0%, #F5B522 62%, #D9860A 100%)"
      : accent === "emerald"
        ? "radial-gradient(circle at 35% 30%, #4EF0A2 0%, #24C477 65%, #169859 100%)"
        : "radial-gradient(circle at 35% 30%, #52E5FF 0%, #23C4E8 65%, #139AC0 100%)";

  const slashColor = accent === "gold" ? "#FFE67D" : accent === "emerald" ? "#5EF7AD" : "#52E5FF";
  const badgeColor = accent === "gold" ? "#D97706" : accent === "emerald" ? "#059669" : "#0C6F8B";
  const bullets = highlights && highlights.length > 0 ? highlights : [subtitle];

  return (
    <AbsoluteFill style={{ fontFamily: FONT_UI, color: "#FFFFFF" }}>
      <ZhoukanBackground variant="teal" drift />
      <Audio src={staticFile(voSrc)} startFrom={0} volume={1.0} />

      <div
        style={{
          position: "absolute",
          left: 72,
          top: 46,
          lineHeight: 1.15,
          opacity: easeOutCubic(seg(t, 0, 0.35)),
        }}
      >
        <div
          style={{
            fontSize: 44,
            fontWeight: 900,
            color: "#FFFFFF",
            textShadow: "0 4px 0 #074457, 0 0 18px rgba(78,226,255,0.45)",
            letterSpacing: 2,
          }}
        >
          {brandTitle} <span style={{ color: "#FFE066" }}>{issue}</span>
        </div>
        <div
          style={{
            fontSize: 34,
            fontWeight: 900,
            color: "#D4F7FF",
            marginLeft: 56,
            textShadow: "0 3px 0 #074457",
            letterSpacing: 2,
          }}
        >
          {domainSubtitle}
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 118,
          top: 158,
          width: 740,
          height: 740,
          transform: `scale(${lerp(0.72, 1, circleSp)})`,
        }}
      >
        <div
          style={{
            position: "absolute",
            right: 40,
            top: 36,
            width: 220,
            height: 16,
            borderRadius: 99,
            background: slashColor,
            transform: "rotate(-45deg)",
          }}
        />
        <div
          style={{
            position: "absolute",
            left: 22,
            bottom: 60,
            width: 196,
            height: 16,
            borderRadius: 99,
            background: slashColor,
            transform: "rotate(-45deg)",
          }}
        />
        <div
          style={{
            position: "absolute",
            inset: 40,
            borderRadius: "50%",
            background: circleGrad,
            boxShadow: "0 22px 58px rgba(0, 0, 0, 0.32), inset 0 0 0 8px rgba(255,255,255,0.42)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: "0 44px",
            textAlign: "center",
          }}
        >
          <div
            style={{
              fontFamily: FONT_NUM,
              fontSize: rangeText.length > 5 ? 114 : 150,
              fontWeight: 900,
              color: "#FFFFFF",
              letterSpacing: 3,
              lineHeight: 1.05,
              whiteSpace: "nowrap",
              textShadow: "0 7px 18px rgba(0,0,0,0.22)",
            }}
          >
            {rangeText}
          </div>
          <div
            style={{
              marginTop: 20,
              fontSize: 34,
              fontWeight: 900,
              color: badgeColor,
              background: ZHOUKAN_TOKENS.creamBg,
              padding: "9px 30px",
              borderRadius: 999,
              boxShadow: "0 6px 16px rgba(0,0,0,0.18)",
              opacity: textIn,
              transform: `translateY(${lerp(14, 0, textIn)}px)`,
            }}
          >
            {title}
          </div>
          <div
            style={{
              marginTop: 18,
              fontSize: 24,
              fontWeight: 700,
              color: "#FFFFFF",
              lineHeight: 1.48,
              maxWidth: 480,
              opacity: textIn,
              textShadow: "0 2px 8px rgba(0,0,0,0.25)",
            }}
          >
            {subtitle}
          </div>
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          right: 78,
          top: 126,
          width: 790,
          background: ZHOUKAN_TOKENS.creamBg,
          border: `4px solid ${slashColor}`,
          borderRadius: 24,
          padding: "22px 30px",
          boxShadow: "0 16px 38px rgba(0, 0, 0, 0.25)",
          transform: `translateY(${lerp(24, 0, cardSp)}px)`,
          opacity: Math.min(1, cardSp * 1.4),
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14 }}>
          <span
            style={{
              background: badgeColor,
              color: "#FFFFFF",
              fontSize: 19,
              fontWeight: 900,
              padding: "5px 16px",
              borderRadius: 999,
            }}
          >
            本段看点剧透
          </span>
          <span style={{ fontSize: 18, color: ZHOUKAN_TOKENS.inkMuted, fontWeight: 800 }}>
            SECTION HIGHLIGHTS
          </span>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {bullets.map((b, i) => (
            <div
              key={b}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 12,
                fontSize: 25,
                fontWeight: 800,
                color: ZHOUKAN_TOKENS.inkDark,
              }}
            >
              <span
                style={{
                  width: 32,
                  height: 32,
                  borderRadius: 10,
                  background: accent === "gold" ? "#FFE066" : "#23C9EC",
                  color: accent === "gold" ? "#5A3200" : "#FFFFFF",
                  fontFamily: FONT_NUM,
                  fontSize: 18,
                  fontWeight: 900,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                0{i + 1}
              </span>
              <span>{b}</span>
            </div>
          ))}
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          right: -10,
          bottom: 58,
          transform: `translateY(${lerp(36, 0, petIn)}px) scale(${lerp(0.86, 1, petIn)})`,
        }}
      >
        <AboutmePetSprite action={pet} width={1160} />
      </div>

      <RankVoSubtitleBar
        speakerName={speakerName}
        text={voBeat.subtitle_zh}
        progress={Math.min(1, t / Math.max(1, durSec - 0.8))}
      />
    </AbsoluteFill>
  );
};
