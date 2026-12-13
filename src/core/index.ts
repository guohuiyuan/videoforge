// VideoForge Core Composable Building Blocks (Lego Barrel Export)

// Audio & SFX
export { OptionalAudio, type OptionalAudioProps } from "./audio/OptionalAudio";
export {
  SFX_REGISTRY,
  SfxTrack,
  planSfxCues,
  type SfxCue,
  type SfxName,
  type SfxSpec,
} from "./audio/SfxTrack";

// Stages & Motion Primitives
export { DynamicBackground, type DynamicBackgroundProps } from "./stage/DynamicBackground";
export {
  ZHOUKAN_TOKENS,
  ZhoukanBackground,
  type ZhoukanBackgroundProps,
} from "./stage/ZhoukanBackground";
export { AnimatedCursor, CameraRig, DieCutCard } from "./stage/OneTakePrimitives";
export {
  CinemaSubtitle,
  FONT_MONO,
  FONT_SANS,
  FloatingCornerLabel,
  FullBodyDafeiyu,
  HairlineChapterBar,
  HairlinePointer,
  LOOKS,
  OneTakeCursor,
  OneTakeGround,
  OneTakeTransition,
  RunnerChapterBar,
  pickSubtitleChunk,
  type CursorKnot,
  type LookName,
  type OneTakeMove,
  type RunnerChapterBarProps,
} from "./stage/OneTakeStage";
export {
  CleanSubtitle,
  CoverWall3D,
  EditorialSurface,
  FloatingVideo3D,
  HairlinePointer3D,
  MacWindow3D,
  type SurfaceKind,
} from "./stage/Stage3DPrimitives";

// Chrome, Navigation & Subtitles
export {
  BottomChapterBar,
  TopProgressBar,
  type BottomChapterBarProps,
  type TopProgressBarProps,
} from "./chrome/TopProgressBar";
export { TopPixelRunnerBar } from "./chrome/TopPixelRunnerBar";
export { BilingualSubtitle, type BilingualSubtitleProps } from "./chrome/BilingualSubtitle";

// Characters (2D Chibi + 2D Fullbody + 3D Three.js Voxel + aboutme-pets Animated WebP)
export { CharacterSprite, type CharacterSpriteProps } from "./characters/CharacterSprite";
export {
  ABOUTME_PETS_MANIFEST,
  AboutmePetSprite,
  DafeiyuPet,
  type AboutmePetMeta,
  type AboutmePetSlug,
  type AboutmePetSpriteProps,
} from "./characters/AboutmePetSprite";
export {
  VoxelChekhovGunCanvas,
  VoxelDaFeiYuCanvas,
  VoxelDaFeiYuStudio,
  getLipLevel,
  type DaFeiYuPose,
  type StudioTheme,
} from "./characters/VoxelCharacter3D";

// Data & Infographic Widgets
export { CompareBar, CountUpCard, StampBadge, TerminalBox } from "./widgets/MotionWidgets";

// Multi-Ratio Publishing Covers
export { BilibiliCover, type BilibiliCoverProps } from "./covers/BilibiliCover";
export { EditorialCover, type EditorialCoverProps } from "./covers/EditorialCover";
export {
  ContrastVoxelCover,
  type ContrastCardSpec,
  type ContrastVoxelCoverProps,
  type CoverRatio,
} from "./covers/ContrastVoxelCover";
export {
  GitHubShowcaseCover,
  type GitHubShowcaseCoverProps,
} from "./covers/GitHubShowcaseCover";
export { OssRankCover, type OssRankCoverProps } from "./covers/OssRankCover";

// Open-Source Ranking Blocks (《大肥鱼开源榜》 / vf-oss-rank)
export {
  buildOssRankTimeline,
  type BuildOssRankTimelineOptions,
  type OssAppendixItem,
  type OssAppendixPage,
  type OssRankBgmSpan,
  type OssRankCallout,
  type OssRankDataset,
  type OssRankItem,
  type OssRankSceneSegment,
  type OssRankTierSpec,
  type OssRankTimelinePlan,
  type OssRankVoBeat,
} from "./ranking/types";
export { RankCardScene, type RankCardSceneProps } from "./ranking/RankCardScene";
export { AppendixPageScene, type AppendixPageSceneProps } from "./ranking/AppendixPageScene";
export { SectionInterstitial, type SectionInterstitialProps } from "./ranking/SectionInterstitial";
export {
  RankEdOutroScene,
  RankOpDisclaimerScene,
  RankOpFormulaScene,
  RankOpOriginScene,
  RankVoSubtitleBar,
} from "./ranking/RankOpEdScenes";
export { OssRankRoot, OssRankVideoShell, type OssRankVideoShellProps } from "./ranking/OssRankVideoShell";
