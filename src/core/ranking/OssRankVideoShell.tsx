import React from "react";
import { AbsoluteFill, Audio, Composition, Sequence, Still, staticFile } from "remotion";
import { clamp01 } from "../../lib/motion";
import { SfxTrack } from "../audio/SfxTrack";
import { OssRankCover, type OssRankCoverProps } from "../covers/OssRankCover";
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

export type OssRankVideoShellProps = {
  dataset: OssRankDataset;
  plan: OssRankTimelinePlan;
  voDir?: string;
  /** Custom resolver takes precedence over voDir. */
  resolveVoSrc?: (beat: OssRankVoBeat) => string;
  speakerName?: string;
  edCtaText?: string;
  footerText?: string;
};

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
  voDir = "audio/vo",
  resolveVoSrc = (b) => `${voDir}/${b.stem}.mp3`,
  speakerName = "大肥鱼",
  edCtaText,
  footerText,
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
            <RankOpDisclaimerScene durationFrames={seg.durationFrames} dataset={dataset} />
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
          {footerText && seg.kind !== "rank_item" && (
            <div style={{ position: "absolute", right: 18, bottom: 6, fontFamily: "Microsoft YaHei", fontSize: 15, color: "#C9EEF4" }}>
              {footerText}
            </div>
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

              if (active?.kind === "rank_item") return 0;
              const target = active && "voBeat" in active ? 0.135 : 0.25;
              return target * fadeIn * fadeOut;
            }}
          />
        </Sequence>
      ))}

      <SfxTrack cues={plan.sfxCues} />
    </AbsoluteFill>
  );
};

const coverSizes = [
  ["16x9", 1920, 1080], ["4x3", 1440, 1080],
  ["3x4", 1080, 1440], ["9x16", 1080, 1920],
] as const;

/** Register the 30 fps episode and four covers. Keep defaultProps serializable for preflight. */
export const OssRankRoot: React.FC<Omit<OssRankVideoShellProps, "resolveVoSrc"> & {
  id: string;
  cover: Omit<OssRankCoverProps, "ratio">;
}> = ({ id, cover, ...props }) => (
  <>
    <Composition id={id} component={OssRankVideoShell} defaultProps={props}
      durationInFrames={props.plan.totalFrames} fps={30} width={1920} height={1080} />
    {coverSizes.map(([ratio, width, height]) => (
      <Still key={ratio} id={`${id}Cover${ratio}`} component={OssRankCover}
        width={width} height={height} defaultProps={{ ...cover, ratio }} />
    ))}
  </>
);
