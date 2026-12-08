import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";

export const ZHOUKAN_TOKENS = {
  tealBg: "#0C6F8B",
  tealPattern: "#085B74",
  caramelBg: "#9B7A5A",
  caramelPattern: "#8B6B4C",
  creamBg: "#FFF9F0",
  peachPill: "#FCE6CE",
  inkBrown: "#4F331A",
  inkDark: "#38210E",
  inkMuted: "#7E5E40",
  biliCyan: "#23C9EC",
  biliCyanDark: "#0284C7",
  biliPink: "#FB7299",
  emerald: "#29D17D",
  emeraldDark: "#059669",
  gold: "#FFD54F",
  goldDeep: "#F2A516",
  goldDark: "#9A5B06",
};

export interface ZhoukanBackgroundProps {
  variant?: "teal" | "caramel";
  drift?: boolean;
}

/**
 * Iconic colorful Bilibili Zhoukan repeating icon backdrop (TV, Star, Crop Frame, Whale)
 * in Deep Ocean Teal (#0C6F8B) or Warm Milk-Tea Caramel (#9B7A5A).
 */
export const ZhoukanBackground: React.FC<ZhoukanBackgroundProps> = ({
  variant = "teal",
  drift = true,
}) => {
  const frame = useCurrentFrame();
  const base = variant === "caramel" ? ZHOUKAN_TOKENS.caramelBg : ZHOUKAN_TOKENS.tealBg;
  const fg = variant === "caramel" ? ZHOUKAN_TOKENS.caramelPattern : ZHOUKAN_TOKENS.tealPattern;
  const tile = 176;
  const shift = drift ? (frame * 0.4) % tile : 0;

  const svg = encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${tile}" height="${tile}" viewBox="0 0 176 176">
      <g fill="${fg}" opacity="0.62">
        <rect x="18" y="22" width="38" height="28" rx="6"/>
        <path d="M27 14 L33 22 M47 14 L41 22" stroke="${fg}" stroke-width="3.5" stroke-linecap="round"/>
        <circle cx="30" cy="36" r="3" fill="${base}"/>
        <circle cx="44" cy="36" r="3" fill="${base}"/>
        <polygon points="126,16 131,28 144,29 134,37 137,50 126,43 115,50 118,37 108,29 121,28"/>
        <path d="M26 108 H54 V136 H26 Z" fill="none" stroke="${fg}" stroke-width="5" stroke-dasharray="10 6"/>
        <circle cx="40" cy="122" r="5"/>
        <ellipse cx="126" cy="122" rx="22" ry="14"/>
        <polygon points="144,122 160,110 157,134"/>
        <circle cx="116" cy="119" r="2.6" fill="${base}"/>
      </g>
    </svg>`
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: base,
        backgroundImage: `url("data:image/svg+xml,${svg}")`,
        backgroundSize: `${tile}px ${tile}px`,
        backgroundPosition: `${shift}px ${shift * 0.7}px`,
      }}
    />
  );
};
