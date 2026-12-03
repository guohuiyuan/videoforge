import React, { useMemo } from "react";
import { ThreeCanvas } from "@remotion/three";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { clamp01, easeInOutCubic, easeOutBack, easeOutExpo, lerp, seg } from "../../lib/motion";

export type DaFeiYuPose =
  | "thinking"
  | "explain"
  | "point"
  | "shock"
  | "clap"
  | "celebrate"
  | "wave";

export type StudioTheme = "lavender" | "sky" | "mint" | "warm" | "night";

interface VoxelBox {
  pos: [number, number, number];
  size: [number, number, number];
  color: string;
}

export const getLipLevel = (globalFrame: number, lipSync?: number[]): number => {
  if (!lipSync || lipSync.length === 0) return 0;
  const idx = Math.max(0, Math.min(lipSync.length - 1, Math.floor(globalFrame)));
  return lipSync[idx] ?? 0;
};

// Palette strictly matched to uploaded blue whale-girl maid reference
const C = {
  skin: "#FFE6DB",
  skinShade: "#F5CBB8",
  blush: "#FDA4AF",
  hairDark: "#1E40AF",
  hairMid: "#3B82F6",
  hairLight: "#60A5FA",
  hairSky: "#93C5FD",
  finNavy: "#1E2A4A",
  finBelly: "#E2E8F0",
  maidNavy: "#1E2647",
  maidNavy2: "#293561",
  white: "#FFFFFF",
  lace: "#E2E8F0",
  ribbonSky: "#38BDF8",
  gold: "#FBBF24",
  eyeDark: "#172554",
  eyeGlow: "#7DD3FC",
  mouthDark: "#BE123C",
  mouthLight: "#FB7185",
  shoe: "#1E294B",
  deskTop: "#E7DFD5",
  deskSide: "#C8BCAE",
  deskAccent: "#A89B8C",
};

const STUDIO_BG: Record<StudioTheme, { top: string; bot: string; rim: string; desk: string }> = {
  lavender: { top: "#8E7FD8", bot: "#B7AEEC", rim: "#E0E7FF", desk: "#E8E2F4" },
  sky:      { top: "#7FB6EE", bot: "#BFDDFB", rim: "#E0F2FE", desk: "#E5EEF8" },
  mint:     { top: "#7CC9A8", bot: "#BCEAD6", rim: "#D1FAE5", desk: "#E4F2EC" },
  warm:     { top: "#E8C7A1", bot: "#F7E5CE", rim: "#FEF3C7", desk: "#F2E6D8" },
  night:    { top: "#15192B", bot: "#242B47", rim: "#60A5FA", desk: "#2A314A" },
};

const VoxelMesh: React.FC<VoxelBox> = ({ pos, size, color }) => (
  <mesh position={pos} castShadow receiveShadow>
    <boxGeometry args={size} />
    <meshStandardMaterial color={color} roughness={0.58} metalness={0.05} />
  </mesh>
);

const DaFeiYuRig: React.FC<{
  pose: DaFeiYuPose;
  globalFrame: number;
  localFrame: number;
  fps: number;
  facing?: "front" | "left" | "right";
  seated?: boolean;
  floatProp?: "question" | "star" | "bulb" | "coin" | "none";
  noEntrance?: boolean;
  lipSync?: number[];
}> = ({ pose, globalFrame, localFrame, fps, facing = "front", seated = false, floatProp = "none", noEntrance = false, lipSync }) => {
  const t = localFrame / fps;
  const gt = globalFrame / fps;

  const lip = getLipLevel(globalFrame, lipSync);
  const mouthOpen = lip > 0.08 ? Math.min(1, (lip - 0.08) / 0.68) : 0;

  // Natural blink every ~3.2s
  const blinkPhase = gt % 3.2;
  const eyeScaleY = blinkPhase > 3.04 && blinkPhase < 3.16 ? 0.14 : 1.0;

  const enterP = easeOutBack(clamp01(t / 0.36), 1.25);
  const scaleAll = noEntrance ? 1 : 0.02 + 0.98 * enterP;

  const breatheY = Math.sin(gt * 3.0) * 0.045;
  const tailWagY = Math.sin(gt * 4.4) * 0.25;
  const tailWagZ = Math.cos(gt * 2.2) * 0.07;
  const ahogeRotZ = Math.sin(gt * 5.0) * 0.14 + mouthOpen * 0.07;
  const earWiggle = Math.sin(gt * 3.6) * 0.06 + (pose === "shock" ? 0.16 : 0);

  const baseYaw = facing === "left" ? -0.26 : facing === "right" ? 0.26 : 0.04;
  const headYaw =
    pose === "thinking"
      ? Math.sin(gt * 1.4) * 0.12 - 0.10
      : pose === "point"
      ? 0.14
      : Math.sin(gt * 1.7) * 0.08 + mouthOpen * 0.04;
  const headTiltZ =
    pose === "thinking"
      ? 0.14 + Math.sin(gt * 1.6) * 0.04
      : pose === "shock"
      ? Math.sin(gt * 18) * 0.05
      : pose === "celebrate"
      ? Math.sin(gt * 6) * 0.07
      : Math.sin(gt * 1.4) * 0.035;
  const headPitchX = pose === "thinking" ? -0.05 : 0.05 * mouthOpen;

  let lArmX = -0.35;
  let lArmZ = 0.28;
  let rArmX = -0.35;
  let rArmZ = -0.28;

  if (pose === "thinking") {
    rArmX = -1.32;
    rArmZ = 0.44;
    lArmX = -0.55;
    lArmZ = 0.34;
  } else if (pose === "explain") {
    lArmX = -0.78 - mouthOpen * 0.32;
    lArmZ = 0.42 + Math.sin(gt * 4.0) * 0.12;
    rArmX = -0.68 - mouthOpen * 0.24;
    rArmZ = -0.42 + Math.cos(gt * 3.6) * 0.12;
  } else if (pose === "point") {
    rArmX = -2.28;
    rArmZ = -0.30 + Math.sin(gt * 4.5) * 0.06;
    lArmX = -0.45;
    lArmZ = 0.35;
  } else if (pose === "shock") {
    lArmX = -2.30;
    lArmZ = 0.42;
    rArmX = -2.30;
    rArmZ = -0.42;
  } else if (pose === "clap") {
    const clapWave = Math.abs(Math.sin(gt * 8.5));
    lArmX = -1.25;
    lArmZ = -0.36 + clapWave * 0.26;
    rArmX = -1.25;
    rArmZ = 0.36 - clapWave * 0.26;
  } else if (pose === "celebrate") {
    lArmX = -2.55 + Math.sin(gt * 7) * 0.14;
    lArmZ = 0.34;
    rArmX = -2.55 + Math.cos(gt * 7) * 0.14;
    rArmZ = -0.34;
  } else if (pose === "wave") {
    rArmX = -2.35;
    rArmZ = -0.52 + Math.sin(gt * 9.5) * 0.30;
    lArmX = -0.42;
    lArmZ = 0.32;
  }

  const headVoxels = useMemo<VoxelBox[]>(
    () => [
      { pos: [0, 0, 0], size: [1.62, 1.46, 1.40], color: C.skin },
      { pos: [-0.50, -0.24, 0.71], size: [0.24, 0.13, 0.04], color: C.blush },
      { pos: [0.50, -0.24, 0.71], size: [0.24, 0.13, 0.04], color: C.blush },
      // Lush cobalt-to-sky hair crown & layered locks
      { pos: [0, 0.68, -0.05], size: [1.78, 0.46, 1.58], color: C.hairMid },
      { pos: [0, 0.26, -0.58], size: [1.84, 1.38, 0.56], color: C.hairDark },
      { pos: [0, -0.56, -0.64], size: [2.00, 1.12, 0.44], color: C.hairMid },
      { pos: [0, -1.16, -0.68], size: [2.14, 0.60, 0.36], color: C.hairLight },
      { pos: [-1.18, -0.82, -0.34], size: [0.46, 0.86, 0.42], color: C.hairLight },
      { pos: [1.18, -0.82, -0.34], size: [0.46, 0.86, 0.42], color: C.hairLight },
      { pos: [-1.34, -1.12, -0.24], size: [0.34, 0.48, 0.32], color: C.hairSky },
      { pos: [1.34, -1.12, -0.24], size: [0.34, 0.48, 0.32], color: C.hairSky },
      { pos: [-0.86, 0.02, 0.16], size: [0.32, 1.34, 0.96], color: C.hairMid },
      { pos: [0.86, 0.02, 0.16], size: [0.32, 1.34, 0.96], color: C.hairMid },
      { pos: [-0.92, -0.62, 0.26], size: [0.28, 0.56, 0.42], color: C.hairLight },
      { pos: [0.92, -0.62, 0.26], size: [0.28, 0.56, 0.42], color: C.hairLight },
      // Layered bangs
      { pos: [-0.54, 0.54, 0.73], size: [0.38, 0.44, 0.16], color: C.hairMid },
      { pos: [-0.14, 0.58, 0.74], size: [0.36, 0.38, 0.16], color: C.hairLight },
      { pos: [0.24, 0.56, 0.74], size: [0.36, 0.42, 0.16], color: C.hairMid },
      { pos: [0.58, 0.50, 0.72], size: [0.34, 0.46, 0.16], color: C.hairDark },
      { pos: [-0.28, 0.74, 0.52], size: [0.52, 0.10, 0.24], color: C.hairSky },
      { pos: [0.34, 0.74, 0.52], size: [0.36, 0.10, 0.24], color: C.hairSky },
      // White frilly maid headband
      { pos: [0, 0.98, 0.18], size: [1.48, 0.24, 0.32], color: C.white },
      { pos: [-0.78, 0.86, 0.18], size: [0.28, 0.34, 0.30], color: C.white },
      { pos: [0.78, 0.86, 0.18], size: [0.28, 0.34, 0.30], color: C.white },
      { pos: [-0.52, 1.12, 0.20], size: [0.22, 0.15, 0.20], color: C.lace },
      { pos: [-0.18, 1.15, 0.20], size: [0.22, 0.17, 0.20], color: C.white },
      { pos: [0.18, 1.15, 0.20], size: [0.22, 0.17, 0.20], color: C.white },
      { pos: [0.52, 1.12, 0.20], size: [0.22, 0.15, 0.20], color: C.lace },
      // Sky-blue ribbon bow
      { pos: [0.86, 0.54, 0.42], size: [0.36, 0.22, 0.18], color: C.ribbonSky },
      { pos: [0.86, 0.54, 0.48], size: [0.12, 0.12, 0.12], color: C.hairDark },
    ],
    []
  );

  const bodyVoxels = useMemo<VoxelBox[]>(
    () => [
      { pos: [0, 0.72, 0], size: [0.42, 0.24, 0.40], color: C.skinShade },
      { pos: [0, 0.24, 0], size: [1.08, 0.88, 0.74], color: C.maidNavy },
      { pos: [0, 0.30, 0.38], size: [0.66, 0.68, 0.08], color: C.white },
      { pos: [0, 0.58, 0.43], size: [0.50, 0.22, 0.12], color: C.maidNavy2 },
      { pos: [0, 0.58, 0.48], size: [0.14, 0.14, 0.10], color: C.ribbonSky },
      { pos: [-0.60, 0.56, 0.04], size: [0.24, 0.24, 0.64], color: C.white },
      { pos: [0.60, 0.56, 0.04], size: [0.24, 0.24, 0.64], color: C.white },
      { pos: [0, -0.36, 0], size: [1.48, 0.48, 1.04], color: C.maidNavy },
      { pos: [0, -0.82, 0], size: [1.86, 0.52, 1.30], color: C.maidNavy2 },
      { pos: [-0.62, -0.96, 0.66], size: [0.22, 0.08, 0.04], color: C.gold },
      { pos: [0.62, -0.96, 0.66], size: [0.22, 0.08, 0.04], color: C.gold },
      { pos: [0, -1.12, 0], size: [1.96, 0.16, 1.38], color: C.white },
      { pos: [0, -0.56, 0.56], size: [1.06, 0.90, 0.14], color: C.white },
      { pos: [0, -1.04, 0.62], size: [1.16, 0.14, 0.12], color: C.lace },
      { pos: [0.26, -0.82, 0.65], size: [0.24, 0.14, 0.04], color: C.hairDark },
      { pos: [0.40, -0.78, 0.65], size: [0.09, 0.10, 0.04], color: C.hairMid },
      ...(seated
        ? []
        : [
            { pos: [-0.34, -1.44, 0] as [number, number, number], size: [0.30, 0.54, 0.30] as [number, number, number], color: C.skin },
            { pos: [0.34, -1.44, 0] as [number, number, number], size: [0.30, 0.54, 0.30] as [number, number, number], color: C.skin },
            { pos: [-0.34, -1.74, 0] as [number, number, number], size: [0.34, 0.24, 0.34] as [number, number, number], color: C.white },
            { pos: [0.34, -1.74, 0] as [number, number, number], size: [0.34, 0.24, 0.34] as [number, number, number], color: C.white },
            { pos: [-0.34, -1.94, 0.08] as [number, number, number], size: [0.36, 0.22, 0.48] as [number, number, number], color: C.shoe },
            { pos: [0.34, -1.94, 0.08] as [number, number, number], size: [0.36, 0.22, 0.48] as [number, number, number], color: C.shoe },
          ]),
    ],
    [seated]
  );

  const propBob = Math.sin(gt * 4.2) * 0.12;

  return (
    <group
      position={[0, (seated ? -0.95 : -0.52) + breatheY, 0]}
      rotation={[0, baseYaw, 0]}
      scale={[scaleAll, scaleAll, scaleAll]}
    >
      {bodyVoxels.map((b, i) => (
        <VoxelMesh key={`b-${i}`} {...b} />
      ))}

      {/* LEFT ARM */}
      <group position={[-0.70, 0.44, 0]} rotation={[lArmX, 0, lArmZ]}>
        <VoxelMesh pos={[0, -0.28, 0]} size={[0.32, 0.60, 0.32]} color={C.maidNavy} />
        <VoxelMesh pos={[0, -0.58, 0]} size={[0.36, 0.14, 0.36]} color={C.white} />
        <VoxelMesh pos={[0, -0.74, 0]} size={[0.26, 0.24, 0.26]} color={C.skin} />
      </group>

      {/* RIGHT ARM */}
      <group position={[0.70, 0.44, 0]} rotation={[rArmX, 0, rArmZ]}>
        <VoxelMesh pos={[0, -0.28, 0]} size={[0.32, 0.60, 0.32]} color={C.maidNavy} />
        <VoxelMesh pos={[0, -0.58, 0]} size={[0.36, 0.14, 0.36]} color={C.white} />
        <VoxelMesh pos={[0, -0.74, 0]} size={[0.26, 0.24, 0.26]} color={C.skin} />
      </group>

      {/* WAGGING WHALE TAIL */}
      <group position={[0.32, -0.82, -0.58]} rotation={[0.12, tailWagY, tailWagZ]}>
        <VoxelMesh pos={[0.22, -0.06, -0.28]} size={[0.48, 0.42, 0.62]} color={C.finNavy} />
        <VoxelMesh pos={[0.66, 0.08, -0.52]} size={[0.56, 0.36, 0.42]} color={C.maidNavy2} />
        <VoxelMesh pos={[1.10, 0.34, -0.64]} size={[0.42, 0.34, 0.34]} color={C.finNavy} />
        <VoxelMesh pos={[1.40, 0.68, -0.70]} size={[0.34, 0.56, 0.18]} color={C.finNavy} />
        <VoxelMesh pos={[1.50, 0.26, -0.70]} size={[0.48, 0.28, 0.18]} color={C.maidNavy2} />
      </group>

      {/* HEAD */}
      <group position={[0, 1.58, 0]} rotation={[headPitchX, headYaw, headTiltZ]}>
        {headVoxels.map((b, i) => (
          <VoxelMesh key={`h-${i}`} {...b} />
        ))}

        {/* AHOGE */}
        <group position={[-0.18, 1.04, 0.08]} rotation={[0, 0, ahogeRotZ]}>
          <VoxelMesh pos={[0, 0.18, 0]} size={[0.12, 0.34, 0.12]} color={C.hairDark} />
          <VoxelMesh pos={[0.18, 0.34, 0]} size={[0.34, 0.12, 0.12]} color={C.hairMid} />
          <VoxelMesh pos={[0.34, 0.24, 0]} size={[0.12, 0.18, 0.12]} color={C.hairLight} />
        </group>

        {/* WHALE EAR-FINS */}
        <group position={[-0.98, 0.22, -0.02]} rotation={[0, 0, 0.35 + earWiggle]}>
          <VoxelMesh pos={[-0.28, 0.04, 0]} size={[0.58, 0.22, 0.32]} color={C.finNavy} />
          <VoxelMesh pos={[-0.26, -0.08, 0]} size={[0.50, 0.09, 0.26]} color={C.finBelly} />
          <VoxelMesh pos={[-0.64, -0.04, 0]} size={[0.24, 0.16, 0.22]} color={C.finNavy} />
        </group>
        <group position={[0.98, 0.22, -0.02]} rotation={[0, 0, -0.35 - earWiggle]}>
          <VoxelMesh pos={[0.28, 0.04, 0]} size={[0.58, 0.22, 0.32]} color={C.finNavy} />
          <VoxelMesh pos={[0.26, -0.08, 0]} size={[0.50, 0.09, 0.26]} color={C.finBelly} />
          <VoxelMesh pos={[0.64, -0.04, 0]} size={[0.24, 0.16, 0.22]} color={C.finNavy} />
        </group>

        {/* SAPPHIRE EYES */}
        <group position={[-0.37, -0.02, 0.71]} scale={[1, eyeScaleY, 1]}>
          <VoxelMesh pos={[0, 0, 0]} size={[0.32, 0.38, 0.06]} color={C.white} />
          <VoxelMesh pos={[0.02, -0.01, 0.02]} size={[0.24, 0.32, 0.06]} color={C.eyeDark} />
          <VoxelMesh pos={[0.02, -0.09, 0.035]} size={[0.20, 0.12, 0.05]} color={C.eyeGlow} />
          <VoxelMesh pos={[-0.04, 0.09, 0.045]} size={[0.09, 0.09, 0.05]} color={C.white} />
        </group>
        <group position={[0.37, -0.02, 0.71]} scale={[1, eyeScaleY, 1]}>
          <VoxelMesh pos={[0, 0, 0]} size={[0.32, 0.38, 0.06]} color={C.white} />
          <VoxelMesh pos={[-0.02, -0.01, 0.02]} size={[0.24, 0.32, 0.06]} color={C.eyeDark} />
          <VoxelMesh pos={[-0.02, -0.09, 0.035]} size={[0.20, 0.12, 0.05]} color={C.eyeGlow} />
          <VoxelMesh pos={[-0.06, 0.09, 0.045]} size={[0.09, 0.09, 0.05]} color={C.white} />
        </group>

        {/* VOICE-120 LIP-SYNC MOUTH */}
        <group position={[0, -0.36, 0.72]}>
          {mouthOpen < 0.08 ? (
            <VoxelMesh pos={[0, 0, 0]} size={[0.22, 0.06, 0.05]} color={C.mouthDark} />
          ) : (
            <>
              <VoxelMesh
                pos={[0, -mouthOpen * 0.03, 0]}
                size={[0.22 + mouthOpen * 0.12, 0.10 + mouthOpen * 0.22, 0.06]}
                color={C.mouthDark}
              />
              <VoxelMesh
                pos={[0, -0.04 - mouthOpen * 0.06, 0.02]}
                size={[0.16 + mouthOpen * 0.06, 0.07 + mouthOpen * 0.08, 0.05]}
                color={C.mouthLight}
              />
            </>
          )}
        </group>
      </group>

      {/* FLOATING 3D STUDIO PROPS ABOVE HEAD */}
      {floatProp === "question" && (
        <group position={[1.55, 2.55 + propBob, 0.2]} rotation={[0, Math.sin(gt * 2.5) * 0.35, 0]}>
          <VoxelMesh pos={[0, 0.48, 0]} size={[0.42, 0.16, 0.16]} color={C.white} />
          <VoxelMesh pos={[0.16, 0.28, 0]} size={[0.16, 0.26, 0.16]} color={C.white} />
          <VoxelMesh pos={[0, 0.14, 0]} size={[0.26, 0.14, 0.16]} color={C.white} />
          <VoxelMesh pos={[0, -0.04, 0]} size={[0.16, 0.18, 0.16]} color={C.white} />
          <VoxelMesh pos={[0, -0.28, 0]} size={[0.16, 0.16, 0.16]} color={C.white} />
        </group>
      )}
      {floatProp === "star" && (
        <group position={[1.55, 2.55 + propBob, 0.2]} rotation={[0, gt * 2.2, 0]}>
          <VoxelMesh pos={[0, 0, 0]} size={[0.38, 0.38, 0.18]} color={C.gold} />
          <VoxelMesh pos={[0, 0, 0]} size={[0.60, 0.16, 0.16]} color={C.gold} />
          <VoxelMesh pos={[0, 0, 0]} size={[0.16, 0.60, 0.16]} color={C.gold} />
        </group>
      )}
      {floatProp === "bulb" && (
        <group position={[1.55, 2.55 + propBob, 0.2]} rotation={[0, Math.sin(gt * 2.2) * 0.3, 0]}>
          <VoxelMesh pos={[0, 0.18, 0]} size={[0.46, 0.46, 0.46]} color="#FEF08A" />
          <VoxelMesh pos={[0, -0.18, 0]} size={[0.26, 0.22, 0.26]} color="#94A3B8" />
        </group>
      )}
      {floatProp === "coin" && (
        <group position={[1.55, 2.55 + propBob, 0.2]} rotation={[0, gt * 3.8, 0]}>
          <VoxelMesh pos={[0, 0, 0]} size={[0.56, 0.56, 0.14]} color={C.gold} />
          <VoxelMesh pos={[0, 0, 0.08]} size={[0.22, 0.32, 0.04]} color="#FEF08A" />
        </group>
      )}
    </group>
  );
};

/**
 * FULL 3D VOXEL STUDIO SCENE — Modeled directly on 浙大猫学长's 3D studio desk shot!
 * Soft pastel studio gradient + real 3D wooden/cream studio desk + smooth 3D camera dolly/orbit +
 * centerpiece 3D Voxel DaFeiYu seated at desk talking with voice-120 lip-sync!
 */
export const VoxelDaFeiYuStudio: React.FC<{
  pose: DaFeiYuPose;
  globalFrame: number;
  theme?: StudioTheme;
  floatProp?: "question" | "star" | "bulb" | "coin" | "none";
  /** Optional 30fps audio RMS lip-sync envelope array (0..1) */
  lipSync?: number[];
  /** Optional smooth 3D camera zoom push */
  cameraPush?: boolean;
  /** Optional 3D desk offset so upper space fits a floating HUD / Mac window */
  anchorY?: number;
}> = ({
  pose,
  globalFrame,
  theme = "lavender",
  floatProp = "none",
  lipSync,
  cameraPush = true,
  anchorY = -0.35,
}) => {
  const localFrame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = localFrame / fps;

  const pal = STUDIO_BG[theme];
  const isPortrait = height > width;
  const baseZStart = isPortrait ? 13.8 : 9.4;
  const baseZEnd = isPortrait ? 12.6 : 8.4;
  const camZ = cameraPush ? lerp(baseZStart, baseZEnd, easeInOutCubic(seg(t, 0, 4.0))) : baseZStart - 0.5;
  const camX = Math.sin(t * 0.75) * 0.32;

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        background: `linear-gradient(180deg, ${pal.top} 0%, ${pal.bot} 100%)`,
        overflow: "hidden",
      }}
    >
      {/* Subtle soft studio spotlight halo behind DaFeiYu */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            "radial-gradient(circle at 50% 62%, rgba(255,255,255,0.28) 0%, rgba(255,255,255,0) 54%)",
          pointerEvents: "none",
        }}
      />
      <ThreeCanvas
        width={width}
        height={height}
        camera={{ position: [camX, 0.85, camZ], fov: 36 }}
        gl={{ alpha: true, antialias: true }}
        style={{ backgroundColor: "transparent" }}
      >
        <ambientLight intensity={1.35} />
        <directionalLight position={[4, 8, 6]} intensity={1.45} color="#FFFDF7" />
        <directionalLight position={[-5, 4, -2]} intensity={0.75} color={pal.rim} />
        <pointLight position={[0, 1.2, 4.5]} intensity={0.4} color="#FFFFFF" />

        <group position={[0, anchorY - 0.62, 0]}>
          {/* Seated 3D Voxel DaFeiYu centered behind studio desk */}
          <DaFeiYuRig
            pose={pose}
            globalFrame={globalFrame}
            localFrame={localFrame}
            fps={fps}
            facing="front"
            seated
            floatProp={floatProp}
            lipSync={lipSync}
          />

          {/* 3D STUDIO DESK (Clean MagicaVoxel desk + front apron + subtle props) */}
          <group position={[0, -1.68, 0.75]}>
            {/* Desk tabletop */}
            <VoxelMesh pos={[0, 0, 0]} size={[6.8, 0.24, 2.2]} color={pal.desk} />
            {/* Desk beveled front rim */}
            <VoxelMesh pos={[0, -0.18, 0.98]} size={[6.8, 0.16, 0.22]} color={C.deskSide} />
            {/* Desk lower body */}
            <VoxelMesh pos={[0, -0.88, 0.1]} size={[6.4, 1.48, 1.9]} color={C.deskAccent} />
            {/* Cute 3D Voxel Mini Coffee Mug on desk left */}
            <VoxelMesh pos={[-1.95, 0.28, 0.25]} size={[0.34, 0.34, 0.34]} color="#FFFFFF" />
            <VoxelMesh pos={[-1.74, 0.28, 0.25]} size={[0.10, 0.18, 0.10]} color="#93C5FD" />
            {/* Cute 3D Voxel Mini Clapperboard / Notebook on desk right */}
            <VoxelMesh pos={[1.85, 0.18, 0.2]} size={[0.75, 0.12, 0.56]} color="#1E293B" />
            <VoxelMesh pos={[1.85, 0.25, 0.2]} size={[0.68, 0.04, 0.48]} color="#F8FAFC" />
          </group>
        </group>
      </ThreeCanvas>
    </div>
  );
};

/**
 * Compact Overlay 3D Voxel DaFeiYu (when needed beside floating cards, with generous headroom)
 */
export const VoxelDaFeiYuCanvas: React.FC<{
  pose: DaFeiYuPose;
  globalFrame: number;
  width?: number;
  height?: number;
  facing?: "front" | "left" | "right";
  floatProp?: "question" | "star" | "bulb" | "coin" | "none";
  lipSync?: number[];
  noEntrance?: boolean;
  cameraZ?: number;
  style?: React.CSSProperties;
}> = ({
  pose,
  globalFrame,
  width = 460,
  height = 500,
  facing = "front",
  floatProp = "none",
  lipSync,
  noEntrance = false,
  cameraZ = 9.2,
  style,
}) => {
  const localFrame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <div style={{ width, height, pointerEvents: "none", ...style }}>
      <ThreeCanvas
        width={width}
        height={height}
        camera={{ position: [0, 0.25, cameraZ], fov: 38 }}
        gl={{ alpha: true, antialias: true }}
        style={{ backgroundColor: "transparent" }}
      >
        <ambientLight intensity={1.38} />
        <directionalLight position={[4, 7, 6]} intensity={1.45} color="#FFFBF0" />
        <directionalLight position={[-5, 3, -3]} intensity={0.75} color="#93C5FD" />
        <DaFeiYuRig
          pose={pose}
          globalFrame={globalFrame}
          localFrame={localFrame}
          fps={fps}
          facing={facing}
          floatProp={floatProp}
          noEntrance={noEntrance}
          lipSync={lipSync}
        />
      </ThreeCanvas>
    </div>
  );
};

/**
 * Dedicated S17 Three.js 3D Voxel Chekhov's Revolver + Spark Burst
 */
export const VoxelChekhovGunCanvas: React.FC<{
  width?: number;
  height?: number;
  fireAtSec: number;
  localSec: number;
}> = ({ width = 920, height = 400, fireAtSec, localSec }) => {
  const fireP = seg(localSec, fireAtSec, fireAtSec + 0.55);
  const recoil = fireP > 0 && fireP < 0.45 ? Math.sin((fireP / 0.45) * Math.PI) : 0;
  const sparkScale = fireP > 0 && fireP < 0.85 ? easeOutExpo(1 - fireP) : 0;
  const rotY = -0.32 + Math.sin(localSec * 1.2) * 0.16;

  return (
    <div style={{ width, height, pointerEvents: "none" }}>
      <ThreeCanvas
        width={width}
        height={height}
        camera={{ position: [0, 0.2, 6.2], fov: 34 }}
        gl={{ alpha: true, antialias: true }}
        style={{ backgroundColor: "transparent" }}
      >
        <ambientLight intensity={1.25} />
        <directionalLight position={[4, 6, 5]} intensity={1.55} color="#FFFDF5" />
        <directionalLight position={[-4, 2, 2]} intensity={0.8} color="#34D399" />

        <group
          position={[-0.3 - recoil * 0.45, 0.05 + recoil * 0.15, 0]}
          rotation={[0, rotY, recoil * 0.28]}
        >
          <VoxelMesh pos={[0.85, 0.42, 0]} size={[2.2, 0.34, 0.34]} color="#64748B" />
          <VoxelMesh pos={[1.86, 0.62, 0]} size={[0.16, 0.16, 0.12]} color="#F8FAFC" />
          <VoxelMesh pos={[-0.42, 0.32, 0]} size={[0.76, 0.64, 0.56]} color="#475569" />
          <VoxelMesh pos={[-0.42, 0.32, 0.30]} size={[0.56, 0.14, 0.08]} color="#CBD5E1" />
          <VoxelMesh pos={[-0.45, -0.08, 0]} size={[1.15, 0.28, 0.32]} color="#334155" />
          <VoxelMesh pos={[-0.55, -0.34, 0]} size={[0.52, 0.12, 0.18]} color="#94A3B8" />
          <VoxelMesh pos={[-1.24, -0.52, 0]} size={[0.54, 1.05, 0.36]} color="#92400E" />
          <VoxelMesh pos={[-1.36, -0.96, 0]} size={[0.64, 0.26, 0.38]} color="#78350F" />
          <VoxelMesh pos={[-1.02, 0.54, 0]} size={[0.24, 0.28, 0.18]} color="#F59E0B" />

          {sparkScale > 0.02 && (
            <group position={[2.25, 0.42, 0]} scale={[sparkScale * 1.45, sparkScale * 1.45, sparkScale * 1.45]}>
              <VoxelMesh pos={[0.2, 0, 0]} size={[0.62, 0.62, 0.62]} color="#FEF08A" />
              <VoxelMesh pos={[0.75, 0.45, 0.2]} size={[0.32, 0.22, 0.22]} color="#F59E0B" />
              <VoxelMesh pos={[0.85, -0.35, -0.15]} size={[0.28, 0.24, 0.24]} color="#FB7185" />
              <VoxelMesh pos={[1.1, 0.08, 0.1]} size={[0.45, 0.18, 0.18]} color="#FBBF24" />
            </group>
          )}
        </group>
      </ThreeCanvas>
    </div>
  );
};
