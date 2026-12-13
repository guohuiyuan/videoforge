import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { easeOutBack, easeOutCubic, lerp, seg, springAt } from "../../lib/motion";
import { AboutmePetSprite } from "../characters/AboutmePetSprite";
import { ZHOUKAN_TOKENS, ZhoukanBackground } from "../stage/ZhoukanBackground";
import type { OssRankDataset, OssRankVoBeat } from "./types";

const FONT_UI =
  '"Microsoft YaHei UI", "PingFang SC", "Noto Sans SC", "Hiragino Sans GB", sans-serif';
const FONT_NUM = '"Arial Rounded MT Bold", "Segoe UI", "Microsoft YaHei UI", sans-serif';
const FONT_MONO = '"Cascadia Code", "JetBrains Mono", Consolas, monospace';

/** Clean dark-glass floating subtitle synced to mascot VO */
export const RankVoSubtitleBar: React.FC<{
  text: string;
  progress: number;
  speakerName?: string;
}> = ({ text, progress, speakerName = "大肥鱼" }) => {
  const chunks = text
    .split(/(?<=[！？。，、])/)
    .map((s) => s.trim())
    .filter(Boolean);
  const lines: string[] = [];
  let buf = "";
  for (const c of chunks) {
    if ((buf + c).length <= 26) {
      buf += c;
    } else {
      if (buf) lines.push(buf);
      buf = c;
    }
  }
  if (buf) lines.push(buf);
  const idx = Math.min(lines.length - 1, Math.max(0, Math.floor(progress * lines.length)));
  const current = lines[idx] ?? text;

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 28,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          background: "rgba(6, 32, 44, 0.88)",
          border: "2.5px solid rgba(82, 229, 255, 0.55)",
          borderRadius: 999,
          padding: "11px 34px",
          color: "#FFFFFF",
          fontFamily: FONT_UI,
          fontSize: 31,
          fontWeight: 800,
          letterSpacing: 0.8,
          boxShadow: "0 10px 28px rgba(0, 0, 0, 0.35)",
          maxWidth: 1460,
          textAlign: "center",
        }}
      >
        <span style={{ color: "#FFE066", marginRight: 10 }}>{speakerName}</span>
        {current}
      </div>
    </div>
  );
};

/** OP Scene 1: Authentic Zhoukan Deep-Teal Unofficial Disclaimer */
export const RankOpDisclaimerScene: React.FC<{ durationFrames: number; dataset?: OssRankDataset }> = ({ durationFrames, dataset }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const fadeOut = 1 - easeOutCubic(seg(t, durationFrames / fps - 0.35, durationFrames / fps));
  const titleIn = easeOutCubic(seg(t, 0.05, 0.45));
  const bodyIn = easeOutCubic(seg(t, 0.25, 0.78));
  const stampSp = springAt(t, 0.5, { omega: 16, zeta: 0.66 });

  return (
    <AbsoluteFill style={{ opacity: fadeOut, fontFamily: FONT_UI, color: "#FFFFFF" }}>
      <ZhoukanBackground variant="teal" />

      <div
        style={{
          position: "absolute",
          top: 96,
          left: 0,
          right: 0,
          textAlign: "center",
          fontSize: 64,
          fontWeight: 900,
          letterSpacing: 4,
          opacity: titleIn,
          transform: `translateY(${lerp(24, 0, titleIn)}px)`,
          textShadow: "0 5px 16px rgba(0,0,0,0.28)",
        }}
      >
        {dataset?.openingTitle ?? "注意事项 - 观看前请仔细阅读"}
      </div>

      <div
        style={{
          position: "absolute",
          left: 168,
          top: 306,
          width: 1000,
          fontSize: 42,
          lineHeight: 1.78,
          fontWeight: 700,
          opacity: bodyIn,
          transform: `translateY(${lerp(26, 0, bodyIn)}px)`,
        }}
      >
        {dataset?.openingTitle && (
          <div style={{ marginBottom: 34, color: "#FFE066", fontWeight: 900 }}>{dataset.mission}</div>
        )}
        <div style={{ marginBottom: 34, color: "#D9F7FF" }}>
          本榜单仅收纳 <span style={{ color: "#FFE066", fontWeight: 900 }}>GitHub 开源</span> 且在 B 站有专题视频的同类软件
        </div>
        <div>本视频内容、数据为个人公开统计</div>
        <div>双维度算法与各项倍率完全透明公开</div>
        <div style={{ color: "#B8ECFA" }}>待核实候选与闭源对照置于片尾附页 · 不计分</div>
      </div>

      <div
        style={{
          position: "absolute",
          right: 168,
          top: 405,
          textAlign: "center",
          transform: `scale(${lerp(0.65, 1, stampSp)})`,
          opacity: Math.min(1, stampSp * 1.4),
        }}
      >
        <div style={{ fontSize: 126, fontWeight: 900, letterSpacing: 6, lineHeight: 1.05, textShadow: "0 8px 24px rgba(0,0,0,0.28)" }}>
          非官方
        </div>
        <div style={{ fontSize: 48, fontWeight: 300, letterSpacing: 6, opacity: 0.88, marginTop: 4 }}>
          unofficial
        </div>
      </div>

      <div style={{ position: "absolute", bottom: 44, left: 0, right: 0, textAlign: "center", fontSize: 24, color: "rgba(255,255,255,0.68)" }}>
        致敬经典《周刊哔哩哔哩排行榜》 · 演示节选用于介绍，并标注原作者与 BV 号
      </div>
    </AbsoluteFill>
  );
};

/** OP Scene 2: Origin + Audience Comment Wall + 3-Step Card + Enlarged 大肥鱼 */
export const RankOpOriginScene: React.FC<{
  dataset: OssRankDataset;
  voBeat: OssRankVoBeat;
  voSrc: string;
  durationFrames: number;
  speakerName?: string;
}> = ({ dataset, voBeat, voSrc, durationFrames, speakerName = "大肥鱼" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const durSec = durationFrames / fps;
  const headIn = easeOutCubic(seg(t, 0.05, 0.45));
  const petIn = easeOutBack(seg(t, 0.1, 0.52));
  const petAction = t < 5.5 ? "wave" : "mutter";
  const appendixCount = dataset.appendixPages.reduce((sum, p) => sum + p.items.length, 0);

  return (
    <AbsoluteFill style={{ fontFamily: FONT_UI, color: "#FFFFFF" }}>
      <ZhoukanBackground variant="teal" />
      <Audio src={staticFile(voSrc)} startFrom={0} volume={1.0} />

      <div
        style={{
          position: "absolute",
          left: 82,
          top: 48,
          opacity: headIn,
          transform: `translateY(${lerp(20, 0, headIn)}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span
            style={{
              background: ZHOUKAN_TOKENS.biliCyan,
              color: "#053B4C",
              fontWeight: 900,
              fontSize: 23,
              padding: "6px 18px",
              borderRadius: 12,
              fontFamily: FONT_NUM,
            }}
          >
            DAFEIYU OSS RANK {dataset.issue}
          </span>
          <span style={{ fontSize: 23, color: "#BCEFFF", fontWeight: 700 }}>
            数据采集基准：{dataset.collectedAt}
          </span>
        </div>

        <div style={{ fontSize: 66, fontWeight: 900, marginTop: 10, letterSpacing: 2, textShadow: "0 5px 18px rgba(0,0,0,0.28)" }}>
          {dataset.brandTitle ?? dataset.title}
          <span style={{ color: "#FFE066", marginLeft: 14 }}>{dataset.issue}</span>
        </div>

        <div style={{ fontSize: 28, color: "#D9F7FF", marginTop: 4, fontWeight: 700 }}>
          本期领域：{dataset.subtitle}
        </div>

        <div
          style={{
            marginTop: 14,
            background: "rgba(255, 249, 240, 0.96)",
            border: "3px solid #FFD54F",
            borderRadius: 16,
            padding: "9px 22px",
            display: "inline-flex",
            alignItems: "center",
            gap: 12,
            boxShadow: "0 8px 22px rgba(0,0,0,0.22)",
          }}
        >
          <span
            style={{
              background: "#F2A516",
              color: "#FFFFFF",
              fontSize: 20,
              fontWeight: 900,
              padding: "4px 14px",
              borderRadius: 999,
            }}
          >
            栏目目的
          </span>
          <span style={{ fontSize: 24, fontWeight: 900, color: ZHOUKAN_TOKENS.inkDark }}>
            {dataset.mission}
          </span>
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 82,
          top: 332,
          width: 1086,
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 16,
        }}
      >
        {dataset.originComments.slice(0, 6).map((c, idx) => {
          const sp = springAt(t, 0.65 + idx * 0.5, { omega: 16, zeta: 0.74 });
          const isCream = idx === 1 || idx === 2 || idx === 5;
          return (
            <div
              key={`${c.user}_${idx}`}
              style={{
                background: isCream ? ZHOUKAN_TOKENS.creamBg : "rgba(6, 44, 58, 0.86)",
                color: isCream ? ZHOUKAN_TOKENS.inkDark : "#FFFFFF",
                border: isCream ? "3px solid #FFD54F" : "2.5px solid rgba(78, 226, 255, 0.55)",
                borderRadius: 18,
                padding: "16px 22px",
                boxShadow: "0 10px 24px rgba(0, 0, 0, 0.22)",
                transform: `translateY(${lerp(28, 0, sp)}px)`,
                opacity: Math.min(1, sp * 1.4),
              }}
            >
              <div
                style={{
                  fontSize: 19,
                  fontWeight: 900,
                  color: isCream ? "#0C6F8B" : "#56E3FF",
                  marginBottom: 6,
                }}
              >
                {c.user}
              </div>
              <div style={{ fontSize: 24, fontWeight: 700, lineHeight: 1.42 }}>
                “{c.text}”
              </div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          position: "absolute",
          left: 82,
          bottom: 110,
          display: "flex",
          gap: 18,
          opacity: easeOutCubic(seg(t, 3.6, 4.2)),
        }}
      >
        <div style={{ background: "rgba(6, 44, 58, 0.78)", border: "2px solid #FFD54F", borderRadius: 14, padding: "10px 22px", fontSize: 24, fontWeight: 800 }}>
          主榜参评：<span style={{ color: "#FFE066", fontSize: 32, fontFamily: FONT_NUM }}>{dataset.mainRank.length}</span> 款开源神器
        </div>
        {appendixCount > 0 && (
          <div style={{ background: "rgba(6, 44, 58, 0.78)", border: "2px solid #56E3FF", borderRadius: 14, padding: "10px 22px", fontSize: 24, fontWeight: 800 }}>
            附页观察：<span style={{ color: "#56E3FF", fontSize: 32, fontFamily: FONT_NUM }}>{appendixCount}</span> 款候选与对照
          </div>
        )}
      </div>

      <div
        style={{
          position: "absolute",
          right: 72,
          top: 52,
          width: 560,
          background: ZHOUKAN_TOKENS.creamBg,
          border: "3.5px solid #56E3FF",
          borderRadius: 22,
          padding: "20px 26px",
          boxShadow: "0 14px 32px rgba(0, 0, 0, 0.25)",
          color: ZHOUKAN_TOKENS.inkDark,
        }}
      >
        <div style={{ fontSize: 20, fontWeight: 900, color: "#0C6F8B", marginBottom: 12 }}>
          ✦ 本期榜单生成流程
        </div>
        {[
          ["01", "锁定领域开源库", "原视频种子 + 评论核对 + 同类搜库"],
          ["02", "核实 B 站高播专题", "检索范围内择高播放，排除同名误匹配"],
          ["03", "双维透明算分", "待核实候选 & 闭源对照收进片尾附页"],
        ].map(([num, h, d]) => (
          <div key={num} style={{ display: "flex", alignItems: "flex-start", gap: 12, marginBottom: 10 }}>
            <span
              style={{
                background: ZHOUKAN_TOKENS.biliCyan,
                color: "#FFFFFF",
                fontFamily: FONT_NUM,
                fontSize: 17,
                fontWeight: 900,
                padding: "3px 10px",
                borderRadius: 8,
                flexShrink: 0,
                marginTop: 2,
              }}
            >
              {num}
            </span>
            <div>
              <div style={{ fontSize: 21, fontWeight: 900, color: ZHOUKAN_TOKENS.inkDark }}>{h}</div>
              <div style={{ fontSize: 17, fontWeight: 700, color: ZHOUKAN_TOKENS.inkMuted }}>{d}</div>
            </div>
          </div>
        ))}
      </div>

      <div style={{ position: "absolute", right: -135, bottom: 56, transform: `scale(${lerp(0.75, 1, petIn)})` }}>
        <AboutmePetSprite action={petAction} width={1040} />
      </div>

      <RankVoSubtitleBar speakerName={speakerName} text={voBeat.subtitle_zh} progress={Math.min(1, t / Math.max(1, durSec - 0.8))} />
    </AbsoluteFill>
  );
};

/** OP Scene 3: Transparent Dual-Dimension Formula + Detective 大肥鱼 */
export const RankOpFormulaScene: React.FC<{
  voBeat: OssRankVoBeat;
  voSrc: string;
  durationFrames: number;
  speakerName?: string;
}> = ({ voBeat, voSrc, durationFrames, speakerName = "大肥鱼" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const durSec = durationFrames / fps;
  const f1 = easeOutCubic(seg(t, 0.15, 0.6));
  const f2 = easeOutCubic(seg(t, 1.2, 1.8));
  const f3 = easeOutCubic(seg(t, 2.5, 3.1));

  const Fraction: React.FC<{ num: string; den: string }> = ({ num, den }) => (
    <span
      style={{
        display: "inline-flex",
        flexDirection: "column",
        alignItems: "center",
        verticalAlign: "middle",
        margin: "0 12px",
        lineHeight: 1.15,
        fontFamily: FONT_MONO,
      }}
    >
      <span style={{ borderBottom: "3px solid #FFFFFF", padding: "0 10px 3px" }}>{num}</span>
      <span style={{ paddingTop: 3 }}>{den}</span>
    </span>
  );

  return (
    <AbsoluteFill style={{ fontFamily: FONT_UI, color: "#FFFFFF" }}>
      <ZhoukanBackground variant="teal" />
      <Audio src={staticFile(voSrc)} startFrom={0} volume={1.0} />

      <div style={{ position: "absolute", left: 90, top: 52 }}>
        <span style={{ background: "#FFD54F", color: "#4A2700", fontSize: 20, fontWeight: 900, padding: "5px 18px", borderRadius: 999 }}>
          TRANSPARENT SCORING FORMULA
        </span>
        <div style={{ fontSize: 58, fontWeight: 900, marginTop: 10, textShadow: "0 4px 14px rgba(0,0,0,0.28)" }}>
          排名计分方法与倍率公示
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          left: 90,
          top: 196,
          width: 1180,
          display: "flex",
          flexDirection: "column",
          gap: 22,
        }}
      >
        <div style={{ background: "rgba(5, 42, 56, 0.80)", border: "3px solid #FFD54F", borderRadius: 22, padding: "22px 32px", opacity: f1 }}>
          <div style={{ fontSize: 40, fontWeight: 900 }}>
            综合总分 ＝ <span style={{ color: "#FFE066" }}>GitHub 开源分</span> ＋{" "}
            <span style={{ color: "#56E3FF" }}>B站互动分</span>
          </div>
        </div>

        <div style={{ background: "rgba(5, 42, 56, 0.68)", border: "2px solid rgba(255, 224, 102, 0.45)", borderRadius: 22, padding: "22px 32px", opacity: f2 }}>
          <div style={{ fontSize: 32, fontWeight: 800 }}>
            <span style={{ color: "#FFE066" }}>GitHub 分</span> ＝（Star ×10 ＋ Fork ×25）×{" "}
            <span style={{ color: "#FFE066" }}>修正G</span>
          </div>
          <div style={{ marginTop: 12, fontSize: 27, fontWeight: 700, color: "#E6FAFF" }}>
            <span style={{ color: "#FFE066" }}>修正G</span> ＝
            <Fraction num="30,000 ＋ Star" den="2 × Star" />
            <span style={{ fontSize: 22, opacity: 0.85 }}>（上限 1.0，平滑抑制头部单维碾压）</span>
          </div>
        </div>

        <div style={{ background: "rgba(5, 42, 56, 0.68)", border: "2px solid rgba(86, 227, 255, 0.45)", borderRadius: 22, padding: "22px 32px", opacity: f3 }}>
          <div style={{ fontSize: 27, fontWeight: 800, whiteSpace: "nowrap" }}>
            <span style={{ color: "#56E3FF" }}>B站分</span> ＝ 播放×
            <span style={{ color: "#FFE066" }}>修正A</span> ＋ 赞×10 ＋ 币×20 ＋ 藏×20 ＋ 评×30 ＋ 享×20 ＋ 弹×10
          </div>
          <div style={{ marginTop: 12, fontSize: 27, fontWeight: 700, color: "#E6FAFF" }}>
            <span style={{ color: "#FFE066" }}>修正A</span> ＝
            <Fraction num="100,000 ＋ 播放" den="2 × 播放" />
            <span style={{ fontSize: 22, opacity: 0.85 }}>（上限 1.0，致敬周刊经典修正机制）</span>
          </div>
        </div>
      </div>

      <div
        style={{
          position: "absolute",
          right: 76,
          top: 58,
          width: 520,
          background: ZHOUKAN_TOKENS.creamBg,
          border: "3.5px solid #FFD54F",
          borderRadius: 22,
          padding: "22px 26px",
          boxShadow: "0 14px 32px rgba(0, 0, 0, 0.26)",
          color: ZHOUKAN_TOKENS.inkDark,
        }}
      >
        <div style={{ fontSize: 21, fontWeight: 900, color: "#B45309", marginBottom: 10 }}>
          🔍 为什么加入修正G 与 修正A？
        </div>
        <div style={{ fontSize: 20, fontWeight: 700, color: ZHOUKAN_TOKENS.inkBrown, lineHeight: 1.56 }}>
          降低星数或播放量单一规模对排序的影响。<strong style={{ color: "#0C6F8B" }}>互动数据不等于满意度</strong>，本榜也不代表性能与质量高低。
        </div>
        <div style={{ marginTop: 12, fontSize: 18, fontWeight: 900, color: "#059669" }}>
          ✦ 右侧焦糖计分栏实时标出真实倍率
        </div>
      </div>

      <div style={{ position: "absolute", right: -155, bottom: 56 }}>
        <AboutmePetSprite action="detective" width={1040} />
      </div>

      <RankVoSubtitleBar speakerName={speakerName} text={voBeat.subtitle_zh} progress={Math.min(1, t / Math.max(1, durSec - 0.8))} />
    </AbsoluteFill>
  );
};

/** ED Outro: Top 3 Recap (ZERO github.com!) + Call-to-Action + Curtsy/Wave 大肥鱼 */
export const RankEdOutroScene: React.FC<{
  dataset: OssRankDataset;
  voBeat: OssRankVoBeat;
  voSrc: string;
  durationFrames: number;
  ctaText?: string;
  speakerName?: string;
}> = ({
  dataset,
  voBeat,
  voSrc,
  durationFrames,
  ctaText = "评论区告诉我：你主力工具是哪款？下期想看哪个开源领域？",
  speakerName = "大肥鱼",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const durSec = durationFrames / fps;
  const top3 = dataset.mainRank.slice(0, 3);
  const appendixCount = dataset.appendixPages.reduce((sum, page) => sum + page.items.length, 0);
  const petAction = t < 5.0 ? "curtsy" : "wave";

  return (
    <AbsoluteFill style={{ fontFamily: FONT_UI, color: "#FFFFFF" }}>
      <ZhoukanBackground variant="teal" />
      <Audio src={staticFile(voSrc)} startFrom={0} volume={1.0} />

      <div style={{ position: "absolute", left: 84, top: 64, width: 1120 }}>
        <span
          style={{
            background: ZHOUKAN_TOKENS.biliCyan,
            color: "#053B4C",
            fontSize: 21,
            fontWeight: 900,
            padding: "6px 18px",
            borderRadius: 999,
          }}
        >
          {dataset.brandTitle ?? dataset.title} {dataset.issue} · 本期汇总
        </span>
        <div style={{ fontSize: 58, fontWeight: 900, marginTop: 12, textShadow: "0 4px 14px rgba(0,0,0,0.28)" }}>
          {dataset.subtitle} · TOP 3 复盘
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 18, marginTop: 28 }}>
          {top3.map((item, idx) => (
            <div
              key={item.id}
              style={{
                background: idx === 0 ? ZHOUKAN_TOKENS.creamBg : "rgba(5, 42, 56, 0.78)",
                color: idx === 0 ? ZHOUKAN_TOKENS.inkDark : "#FFFFFF",
                border: idx === 0 ? "4px solid #FFD54F" : "2.5px solid rgba(86, 227, 255, 0.45)",
                borderRadius: 20,
                padding: "20px 28px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                boxShadow: "0 10px 24px rgba(0,0,0,0.22)",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
                <span
                  style={{
                    fontFamily: FONT_NUM,
                    fontSize: 42,
                    fontWeight: 900,
                    color: item.rank === 1 ? "#E59010" : item.rank === 2 ? "#56E3FF" : "#4EF0A2",
                    width: 78,
                  }}
                >
                  #{item.rank}
                </span>
                <div>
                  <div style={{ fontSize: 34, fontWeight: 900 }}>{item.name}</div>
                  <div style={{ fontSize: 19, color: item.rank === 1 ? ZHOUKAN_TOKENS.inkMuted : "#BCEFFF", fontFamily: FONT_MONO }}>
                    {item.repo} · ★ {item.stars.toLocaleString("en-US")}
                  </div>
                </div>
              </div>
              <div style={{ textAlign: "right" }}>
                <div style={{ fontFamily: FONT_NUM, fontSize: 38, fontWeight: 900, color: item.rank === 1 ? "#C26D00" : "#FFE066" }}>
                  {item.scores.total.toLocaleString("en-US")} pts
                </div>
                <div style={{ fontSize: 18, color: item.rank === 1 ? "#0C6F8B" : "#BCEFFF", fontFamily: FONT_MONO }}>
                  采样专题：{item.bili.bvid}
                </div>
              </div>
            </div>
          ))}
        </div>

        <div
          style={{
            marginTop: 28,
            background: "linear-gradient(90deg, #FFD54F 0%, #F2A516 100%)",
            color: "#3F2100",
            borderRadius: 18,
            padding: "20px 30px",
            fontSize: 28,
            fontWeight: 900,
            boxShadow: "0 12px 28px rgba(0, 0, 0, 0.25)",
          }}
        >
          💬 {ctaText}
        </div>

        <div style={{ marginTop: 18, fontSize: 21, color: "#D4F7FF" }}>
          全部 {dataset.mainRank.length} 款主榜{appendixCount > 0 ? ` + ${appendixCount} 款附页` : ""}名单见简介 / 置顶评论 · 看板娘素材：hunmer/aboutme-pets
        </div>
      </div>

      <div style={{ position: "absolute", right: -120, bottom: 72 }}>
        <AboutmePetSprite action={petAction} width={1040} />
      </div>

      <RankVoSubtitleBar speakerName={speakerName} text={voBeat.subtitle_zh} progress={Math.min(1, t / Math.max(1, durSec - 0.8))} />
    </AbsoluteFill>
  );
};
