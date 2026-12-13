import type { SfxCue } from "../audio/SfxTrack";
import type { AboutmePetSlug } from "../characters/AboutmePetSprite";

export interface OssRankItem {
  id: string;
  rank: number;
  name: string;
  /** Pure owner/repo string — NEVER prepend github.com/ (Xiaohongshu compliance) */
  repo: string;
  stars: number;
  forks: number;
  lang: string;
  license: string;
  sourceTag: string;
  features: string[];
  pitch: string;
  specs: string;
  detail: string;
  icon?: string;
  updatedAt?: string;
  clipSec: number;
  clipFile: string;
  multipliers: {
    corrG: number;
    corrA: number;
    star: number;
    fork: number;
    like: number;
    coin: number;
    favorite: number;
    reply: number;
    share: number;
    danmaku: number;
  };
  bili: {
    bvid: string;
    title: string;
    author: string;
    pubDate?: string;
    duration: number;
    view: number;
    like: number;
    coin: number;
    favorite: number;
    reply: number;
    share: number;
    danmaku: number;
  };
  scores: {
    github: number;
    bilibili: number;
    total: number;
  };
  subRanks: {
    star: number;
    view: number;
    favorite: number;
  };
}

export interface OssAppendixItem {
  name: string;
  /** Pure owner/repo for OSS gems, or short label for closed-source benchmarks */
  repo: string;
  badge: string;
  note: string;
  icon?: string;
  /** Real GitHub latest commit date (YYYY-MM-DD) for OSS gems */
  updatedAt?: string;
}

export interface OssAppendixPage {
  pageTitle: string;
  subtitle: string;
  kind: "oss_no_video" | "closed_source" | "candidate_observation";
  items: OssAppendixItem[];
}

export interface OssRankVoBeat {
  index: number;
  stem: string;
  subtitle_zh: string;
  duration_sec: number;
  duration_frames: number;
}

export interface OssRankDataset {
  brandTitle?: string;
  openingTitle?: string;
  issue: string;
  title: string;
  mission: string;
  subtitle: string;
  collectedAt: string;
  seedBvid?: string;
  seedRepo?: string;
  originComments: Array<{ user: string; text: string }>;
  mainRank: OssRankItem[];
  appendixPages: OssAppendixPage[];
}

export interface OssRankTierSpec {
  id: string;
  fromRank: number;
  toRank: number;
  rangeText: string;
  title: string;
  subtitle: string;
  highlights?: string[];
  pet: AboutmePetSlug | (string & {});
  accent: "cyan" | "gold" | "emerald";
  voBeatIndex: number;
  bgmSlot: number;
}

export interface OssRankCallout {
  text: string;
  pet?: AboutmePetSlug | (string & {});
}

export type OssRankSceneSegment =
  | { kind: "op_disclaimer"; id: string; startFrame: number; durationFrames: number; bgmSlot: number }
  | { kind: "op_origin"; id: string; startFrame: number; durationFrames: number; voBeat: OssRankVoBeat; bgmSlot: number }
  | { kind: "op_formula"; id: string; startFrame: number; durationFrames: number; voBeat: OssRankVoBeat; bgmSlot: number }
  | {
      kind: "interstitial";
      id: string;
      startFrame: number;
      durationFrames: number;
      rangeText: string;
      title: string;
      subtitle: string;
      highlights?: string[];
      pet: AboutmePetSlug | (string & {});
      accent: "cyan" | "gold" | "emerald";
      voBeat: OssRankVoBeat;
      bgmSlot: number;
    }
  | {
      kind: "rank_item";
      id: string;
      startFrame: number;
      durationFrames: number;
      item: OssRankItem;
      callout?: OssRankCallout;
      isChampion?: boolean;
      bgmSlot: number;
    }
  | {
      kind: "appendix_page";
      id: string;
      startFrame: number;
      durationFrames: number;
      pageIndex: number;
      page: OssAppendixPage;
      bgmSlot: number;
    }
  | { kind: "ed_outro"; id: string; startFrame: number; durationFrames: number; voBeat: OssRankVoBeat; bgmSlot: number };

export interface OssRankBgmSpan {
  slot: number;
  file: string;
  startFrame: number;
  durationFrames: number;
}

export interface OssRankTimelinePlan {
  scenes: OssRankSceneSegment[];
  bgmSpans: OssRankBgmSpan[];
  sfxCues: SfxCue[];
  totalFrames: number;
  totalSec: number;
}

type DistributiveOmit<T, K extends keyof any> = T extends any ? Omit<T, K> : never;

export interface BuildOssRankTimelineOptions {
  dataset: OssRankDataset;
  voBeats: OssRankVoBeat[];
  tiers: OssRankTierSpec[];
  bgmFiles: Record<number, string>;
  callouts?: Record<number, OssRankCallout>;
  appendixVoBeatIndex?: number;
  appendixInterstitial?: {
    title: string;
    subtitle: string;
    highlights?: string[];
    pet?: AboutmePetSlug | (string & {});
    bgmSlot?: number;
  };
  edVoBeatIndex: number;
  fps?: number;
  /** Frames per appendix page (default 540 = 18.0s for comfortable reading) */
  appendixFramesPerPage?: number;
  /** Extra champion reveal lead-in frames on #1 (default 30 = 1.0s) */
  championLeadFrames?: number;
}

/**
 * Reusable timeline compiler for 《大肥鱼开源榜》(vf-oss-rank):
 * - Drives all OP / Interstitial / ED durations from real TTS frames
 * - Enforces ZERO BGM overlap during `rank_item` clips (bgmSpans strictly skip `rank_item`)
 * - Automatically plans anti-collision SFX cues
 */
export function buildOssRankTimeline(opts: BuildOssRankTimelineOptions): OssRankTimelinePlan {
  const fps = opts.fps ?? 30;
  const appendixFrames = opts.appendixFramesPerPage ?? 540;
  const championLead = opts.championLeadFrames ?? 30;

  const beatMap = new Map(opts.voBeats.map((b) => [b.index, b]));
  const getBeat = (idx: number): OssRankVoBeat => {
    const b = beatMap.get(idx);
    if (!b) throw new Error(`Missing VO beat index ${idx}`);
    return b;
  };

  const scenes: OssRankSceneSegment[] = [];
  const sfxCues: SfxCue[] = [];
  let cursor = 0;

  const push = (seg: DistributiveOmit<OssRankSceneSegment, "startFrame">) => {
    const full = { ...seg, startFrame: cursor } as OssRankSceneSegment;
    scenes.push(full);
    cursor += seg.durationFrames;
    return full;
  };

  // 1. OP Disclaimer (6.0s)
  const sDisc = push({ kind: "op_disclaimer", id: "op_disclaimer", durationFrames: 6 * fps, bgmSlot: 1 });
  sfxCues.push({ frame: sDisc.startFrame + 6, sound: "chime", volumeMultiplier: 0.75 });

  // 2. OP Origin
  const b1 = getBeat(1);
  const sOrig = push({ kind: "op_origin", id: "op_origin", durationFrames: b1.duration_frames + 24, voBeat: b1, bgmSlot: 1 });
  sfxCues.push({ frame: sOrig.startFrame + 2, sound: "whoosh" });
  sfxCues.push({ frame: sOrig.startFrame + 32, sound: "pop", volumeMultiplier: 0.7 });
  sfxCues.push({ frame: sOrig.startFrame + 76, sound: "pop", volumeMultiplier: 0.7 });
  sfxCues.push({ frame: sOrig.startFrame + 120, sound: "pop", volumeMultiplier: 0.7 });

  // 3. OP Formula
  const b2 = getBeat(2);
  const sForm = push({ kind: "op_formula", id: "op_formula", durationFrames: b2.duration_frames + 24, voBeat: b2, bgmSlot: 1 });
  sfxCues.push({ frame: sForm.startFrame + 2, sound: "whoosh" });
  sfxCues.push({ frame: sForm.startFrame + 36, sound: "tick" });
  sfxCues.push({ frame: sForm.startFrame + 86, sound: "ding", volumeMultiplier: 0.8 });

  const byRank = new Map(opts.dataset.mainRank.map((r) => [r.rank, r]));

  // 4. Tiers (Interstitial + Countdown Rank Items)
  for (const tier of opts.tiers) {
    const bt = getBeat(tier.voBeatIndex);
    const sInt = push({
      kind: "interstitial",
      id: `interstitial_${tier.id}`,
      durationFrames: bt.duration_frames + (tier.accent === "gold" ? 26 : 22),
      rangeText: tier.rangeText,
      title: tier.title,
      subtitle: tier.subtitle,
      highlights: tier.highlights,
      pet: tier.pet,
      accent: tier.accent,
      voBeat: bt,
      bgmSlot: tier.bgmSlot,
    });
    sfxCues.push({ frame: sInt.startFrame + 2, sound: tier.accent === "gold" ? "thud" : "whoosh", volumeMultiplier: 0.85 });
    sfxCues.push({ frame: sInt.startFrame + 16, sound: "sparkle", volumeMultiplier: 0.85 });

    for (let r = tier.fromRank; r >= tier.toRank; r--) {
      const item = byRank.get(r);
      if (!item) continue;
      const isChamp = r === 1;
      const dur = Math.round(item.clipSec * fps) + (isChamp ? championLead : 0);
      const callout = opts.callouts?.[r];
      const seg = push({
        kind: "rank_item",
        id: `rank_${r}`,
        durationFrames: dur,
        item,
        callout,
        isChampion: isChamp,
        bgmSlot: tier.bgmSlot,
      });
      sfxCues.push({ frame: seg.startFrame + 1, sound: r <= 3 ? "thud" : "whoosh", volumeMultiplier: 0.78 });
      sfxCues.push({
        frame: seg.startFrame + (isChamp ? championLead + 2 : 14),
        sound: isChamp ? "chime" : "stamp",
        volumeMultiplier: isChamp ? 0.95 : 0.8,
      });
      if (callout) {
        sfxCues.push({ frame: seg.startFrame + 42, sound: isChamp ? "sparkle" : "ding", volumeMultiplier: 0.82 });
      }
    }
  }

  // 5. Optional Appendix Interstitial + Pages
  const outroSlot = opts.appendixInterstitial?.bgmSlot ?? 4;
  if (opts.dataset.appendixPages.length > 0 && typeof opts.appendixVoBeatIndex === "number") {
    const ba = getBeat(opts.appendixVoBeatIndex);
    const sAppInt = push({
      kind: "interstitial",
      id: "interstitial_appendix",
      durationFrames: ba.duration_frames + 22,
      rangeText: "附页",
      title: opts.appendixInterstitial?.title ?? "场外观察名单（不计分）",
      subtitle: opts.appendixInterstitial?.subtitle ?? "B 站暂无专题视频的开源遗珠 + 闭源标杆对照",
      highlights: opts.appendixInterstitial?.highlights,
      pet: opts.appendixInterstitial?.pet ?? "bubble",
      accent: "cyan",
      voBeat: ba,
      bgmSlot: outroSlot,
    });
    sfxCues.push({ frame: sAppInt.startFrame + 2, sound: "whoosh" });
    sfxCues.push({ frame: sAppInt.startFrame + 16, sound: "pop" });

    opts.dataset.appendixPages.forEach((page, idx) => {
      const seg = push({
        kind: "appendix_page",
        id: `appendix_${idx + 1}`,
        durationFrames: appendixFrames,
        pageIndex: idx,
        page,
        bgmSlot: outroSlot,
      });
      sfxCues.push({ frame: seg.startFrame + 4, sound: "pop", volumeMultiplier: 0.72 });
      sfxCues.push({ frame: seg.startFrame + 18, sound: "click", volumeMultiplier: 0.65 });
    });
  }

  // 6. ED Outro
  const bEd = getBeat(opts.edVoBeatIndex);
  const sEd = push({
    kind: "ed_outro",
    id: "ed_outro",
    durationFrames: bEd.duration_frames + 45,
    voBeat: bEd,
    bgmSlot: outroSlot,
  });
  sfxCues.push({ frame: sEd.startFrame + 4, sound: "sparkle", volumeMultiplier: 0.85 });

  // Build BGM spans strictly SKIPPING `rank_item` scenes so original Bilibili clips never clash with BGM!
  const bgmSpans: OssRankBgmSpan[] = [];
  for (const s of scenes) {
    if (s.kind === "rank_item") continue;
    const file = opts.bgmFiles[s.bgmSlot] ?? opts.bgmFiles[1];
    const last = bgmSpans[bgmSpans.length - 1];
    if (last && last.slot === s.bgmSlot && last.startFrame + last.durationFrames === s.startFrame) {
      last.durationFrames = s.startFrame + s.durationFrames - last.startFrame;
    } else if (file) {
      bgmSpans.push({ slot: s.bgmSlot, file, startFrame: s.startFrame, durationFrames: s.durationFrames });
    }
  }

  return {
    scenes,
    bgmSpans,
    sfxCues,
    totalFrames: cursor,
    totalSec: Number((cursor / fps).toFixed(2)),
  };
}
