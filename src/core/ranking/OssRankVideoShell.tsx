import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { clamp01 } from "../../lib/motion";
import { SfxTrack } from "../audio/SfxTrack";
import { AppendixPageScene } from "./AppendixPageScene";
import { RankCardScene } from "./RankCardScene";
import {
  RankEdOutroScene,
  RankOpDisclaimerScene,
  RankOpFormulaScene,
  RankOpOriginScene,
} from "./RankOpEdScenes";
import { SectionInterstitial } from "./SectionInterstitial";
import type {
  OssRankDataset,
  OssRankSceneSegment,
  OssRankTimelinePlan,
  OssRankVoBeat,
} from "./types";

function findSceneAt(scenes: OssRankSceneSegment[], globalFrame: number): OssRankSceneSegment | undefined {
  for (const s of scenes) {
    if (globalFrame >= s.startFrame && globalFrame < s.startFrame + s.durationFrames) {
      return s;
    }
  }
  return undefined;
}

export interface OssRankVideoShellProps {
  dataset: OssRankDataset;
  plan: OssRankTimelinePlan;
  /** Resolve a VO beat into its public/ relative path (default: `audio/vo/${beat.stem}.mp3`) */
  resolveVoSrc?: (beat: OssRankVoBeat) => string;
  speakerName?: string;
  edCtaText?: string;
}

/**
 * Turnkey composition shell for 《大肥鱼开源榜》(vf-oss-rank):
 * - Renders OP Disclaimer -> OP Origin -> OP Formula -> Section Interstitials & Rank Cards ->
 *   Appendix Pages (18s/page) -> ED Outro
 * - Guarantees ZERO BGM overlap during original Bilibili clips (`rank_item` scenes)
 * - Integrates VideoForge anti-collision `SfxTrack`
 */
export const OssRankVideoShell: React.FC<OssRankVideoShellProps> = ({
  dataset,
  plan,
  resolveVoSrc = (b) => `audio/vo/${b.stem}.mp3`,
  speakerName = "大肥鱼",
  edCtaText,
}) => {
  const totalAppendixPages = dataset.appendixPages.length;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0C6F8B" }}>
      {plan.scenes.map((seg) => (
        <Sequence
          key={seg.id}
          name={seg.id}
          from={seg.startFrame}
          durationInFrames={seg.durationFrames}
        >
          {seg.kind === "op_disclaimer" && (
            <RankOpDisclaimerScene durationFrames={seg.durationFrames} />
          )}
          {seg.kind === "op_origin" && (
            <RankOpOriginScene
              dataset={dataset}
              voBeat={seg.voBeat}
              voSrc={resolveVoSrc(seg.voBeat)}
              durationFrames={seg.durationFrames}
              speakerName={speakerName}
            />
          )}
          {seg.kind === "op_formula" && (
            <RankOpFormulaScene
              voBeat={seg.voBeat}
              voSrc={resolveVoSrc(seg.voBeat)}
              durationFrames={seg.durationFrames}
              speakerName={speakerName}
            />
          )}
          {seg.kind === "interstitial" && (
            <SectionInterstitial
              brandTitle={dataset.brandTitle ?? dataset.title}
              issue={dataset.issue}
              domainSubtitle={dataset.subtitle}
              rangeText={seg.rangeText}
              title={seg.title}
              subtitle={seg.subtitle}
              highlights={seg.highlights}
              pet={seg.pet}
              accent={seg.accent}
              voBeat={seg.voBeat}
              voSrc={resolveVoSrc(seg.voBeat)}
              durationFrames={seg.durationFrames}
              speakerName={speakerName}
            />
          )}
          {seg.kind === "rank_item" && (
            <RankCardScene
              item={seg.item}
              durationFrames={seg.durationFrames}
              callout={seg.callout}
              isChampion={seg.isChampion}
            />
          )}
          {seg.kind === "appendix_page" && (
            <AppendixPageScene
              pageIndex={seg.pageIndex}
              totalPages={totalAppendixPages}
              page={seg.page}
              durationFrames={seg.durationFrames}
            />
          )}
          {seg.kind === "ed_outro" && (
            <RankEdOutroScene
              dataset={dataset}
              voBeat={seg.voBeat}
              voSrc={resolveVoSrc(seg.voBeat)}
              durationFrames={seg.durationFrames}
              ctaText={edCtaText}
              speakerName={speakerName}
            />
          )}
        </Sequence>
      ))}

      {/* BGM spans ONLY cover OP / Interstitials / Appendix / ED — never clash with rank clips */}
      {plan.bgmSpans.map((span) => (
        <Sequence
          key={`bgm_${span.slot}_${span.startFrame}`}
          name={`BGM_${span.slot}`}
          from={span.startFrame}
          durationInFrames={span.durationFrames}
        >
          <Audio
            src={staticFile(span.file)}
            loop
            volume={(localFrame) => {
              const globalFrame = span.startFrame + localFrame;
              const fadeIn = clamp01(localFrame / 18);
              const fadeOut = clamp01((span.durationFrames - localFrame) / 22);
              const active = findSceneAt(plan.scenes, globalFrame);

              let target = 0.24;
              if (active?.kind === "rank_item") {
                target = 0;
              } else if (
                active?.kind === "op_origin" ||
                active?.kind === "op_formula" ||
                active?.kind === "interstitial" ||
                active?.kind === "ed_outro"
              ) {
                target = 0.135;
              } else {
                target = 0.25;
              }
              return target * fadeIn * fadeOut;
            }}
          />
        </Sequence>
      ))}

      <SfxTrack cues={plan.sfxCues} />
    </AbsoluteFill>
  );
};
