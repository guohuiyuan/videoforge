#!/usr/bin/env python3
"""
Reusable full-body sprite generator & white-background cutout tool for know2video (AGPL-3.0).
Locks character DNA + base seed, generates portrait full-body poses on pure white backdrop,
removes outer white cleanly without eating enclosed white clothes/socks/eyes, and anchors bottom-center.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

DEFAULT_NEG = (
    "lowres, bad anatomy, bad hands, extra fingers, missing fingers, text, watermark, signature, logo, "
    "blurry, jpeg artifacts, complex background, scenery, gradient background, floor shadow, drop shadow, "
    "border, frame, multiple girls, 2girls, cropped legs, cut off feet, cat ears, fox ears, pointy ears on top of head"
)


def cutout_white_bg(pil_img: Image.Image, tol: float = 26.0, soft_band: float = 16.0) -> Image.Image:
    rgba = np.array(pil_img.convert("RGBA"))
    rgb = rgba[:, :, :3].astype(np.float32)
    h, w, _ = rgb.shape

    border = np.concatenate([rgb[0, :, :], rgb[h - 1, :, :], rgb[:, 0, :], rgb[:, w - 1, :]], axis=0)
    bg = np.median(border, axis=0).astype(np.float32)
    dist = np.linalg.norm(rgb - bg[None, None, :], axis=2)

    bg_candidate = (dist <= tol).astype(np.uint8)
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    fg_raw = (1 - bg_candidate).astype(np.uint8)
    k_seal = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    fg_closed = cv2.morphologyEx(fg_raw, cv2.MORPH_CLOSE, k_seal)
    fg_sealed = cv2.dilate(fg_closed, k3, iterations=1)
    bg_sealed = (1 - fg_sealed).astype(np.uint8)

    _, labels = cv2.connectedComponents(bg_sealed, connectivity=4)
    border_labels = set(
        np.concatenate([labels[0, :], labels[h - 1, :], labels[:, 0], labels[:, w - 1]]).tolist()
    )
    border_labels.discard(0)

    outer_sealed = np.isin(labels, list(border_labels)).astype(np.uint8)
    is_outer_bg = (cv2.dilate(outer_sealed, k3, iterations=1) > 0) & (bg_candidate > 0)

    strict_bg = (dist <= tol * 0.45).astype(np.uint8) & (~is_outer_bg).astype(np.uint8)
    n2, l2, stats, _ = cv2.connectedComponentsWithStats(strict_bg, connectivity=4)
    min_pocket = max(30, int(h * w * 0.0004))
    for lbl in range(1, n2):
        area = stats[lbl, cv2.CC_STAT_AREA]
        if area >= min_pocket:
            mask_lbl = l2 == lbl
            if float(dist[mask_lbl].mean()) < tol * 0.25:
                cx = stats[lbl, cv2.CC_STAT_LEFT] + stats[lbl, cv2.CC_STAT_WIDTH] / 2
                cy = stats[lbl, cv2.CC_STAT_TOP] + stats[lbl, cv2.CC_STAT_HEIGHT] / 2
                in_upper_white = (0.28 * w <= cx <= 0.72 * w) and (0.08 * h <= cy <= 0.72 * h)
                in_socks = (0.32 * w <= cx <= 0.68 * w) and (0.78 * h <= cy <= 0.92 * h) and area < int(h * w * 0.006)
                if not (in_upper_white or in_socks):
                    is_outer_bg |= mask_lbl

    alpha = np.where(is_outer_bg, 0.0, 255.0).astype(np.float32)
    bg_u8 = is_outer_bg.astype(np.uint8)
    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    near_bg = (cv2.dilate(bg_u8, k5, iterations=1) > 0) & (~is_outer_bg)
    ramp = np.clip((dist - tol * 0.7) / max(soft_band, 1.0), 0.0, 1.0)
    alpha[near_bg] = np.minimum(alpha[near_bg], ramp[near_bg] * 255.0)

    fringe = near_bg & (alpha > 0) & (alpha < 245)
    if np.any(fringe):
        a = np.clip(alpha[fringe] / 255.0, 0.15, 1.0)[:, None]
        fg = (rgb[fringe] - (1.0 - a) * bg[None, :]) / a
        rgb[fringe] = np.clip(fg, 0, 255)

    fg_mask = (alpha > 20).astype(np.uint8)
    nf, lf, fstats, _ = cv2.connectedComponentsWithStats(fg_mask, connectivity=8)
    if nf > 2:
        max_area = max(fstats[1:, cv2.CC_STAT_AREA])
        for lbl in range(1, nf):
            if fstats[lbl, cv2.CC_STAT_AREA] < max(30, int(max_area * 0.001)):
                alpha[lf == lbl] = 0.0

    out = np.dstack([rgb.astype(np.uint8), np.clip(alpha, 0, 255).astype(np.uint8)])
    return Image.fromarray(out, mode="RGBA")


def normalize_portrait(sprite: Image.Image, target_w: int = 840, target_h: int = 1280) -> Image.Image:
    arr = np.array(sprite)
    ys, xs = np.where(arr[:, :, 3] > 24)
    if len(xs) == 0:
        return sprite
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    cropped = sprite.crop((x0, y0, x1, y1))
    cw, ch = cropped.size
    scale = min((target_w * 0.90) / cw, (target_h * 0.93) / ch)
    nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    px = (target_w - nw) // 2
    py = target_h - nh - int(target_h * 0.025)
    canvas.paste(resized, (px, py), resized)
    return canvas


def submit_and_wait(latent_py: Path, prompt: str, negative: str, seed: int, out_path: Path) -> None:
    job_id = None
    for attempt in range(1, 6):
        proc = subprocess.run(
            [
                sys.executable,
                str(latent_py),
                "image",
                "--prompt",
                prompt,
                "--negative",
                negative,
                "--resolution",
                "portrait",
                "--steps",
                "10",
                "--sampler",
                "euler",
                "--scheduler",
                "sgm_uniform",
                "--seed",
                str(seed),
                "--no-wait",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0:
            job_id = json.loads(proc.stdout)["id"]
            break
        time.sleep(2)
    if not job_id:
        raise RuntimeError("Failed to queue image generation job")

    time.sleep(5)
    for _ in range(30):
        proc = subprocess.run(
            [sys.executable, str(latent_py), "job", job_id, "--download", str(out_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0:
            data = json.loads(proc.stdout)
            if data.get("status") == "succeeded" and out_path.exists():
                return
            if data.get("status") in ("failed", "canceled"):
                raise RuntimeError(f"Job {job_id} ended with {data.get('status')}")
        time.sleep(3)
    raise RuntimeError(f"Timed out waiting for job {job_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Cut out or generate full-body transparent character sprites")
    parser.add_argument("--cutout", help="Cut out an existing solid-white-background image to --out")
    parser.add_argument("--dna", help="Locked character full-body DNA prompt (for generation mode)")
    parser.add_argument("--pose", help="Pose/prop prompt tail (for generation mode)")
    parser.add_argument("--seed", type=int, default=20261136, help="Generation seed")
    parser.add_argument("--negative", default=DEFAULT_NEG, help="Negative prompt")
    parser.add_argument("--out", required=True, help="Output transparent PNG path")
    args = parser.parse_args()

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.cutout:
        src = Image.open(args.cutout)
        normalize_portrait(cutout_white_bg(src)).save(out_path)
        print(f"[CUTOUT] -> {out_path}")
        return 0

    if not args.dna or not args.pose:
        parser.error("Provide either --cutout <file> OR both --dna and --pose")

    latent_py = Path(__file__).resolve().parents[1] / "latent_media.py"
    if not latent_py.is_file():
        latent_py = Path.cwd() / "tools" / "latent_media.py"

    tmp_raw = out_path.with_suffix(".raw.png")
    submit_and_wait(latent_py, f"{args.dna}, {args.pose}", args.negative, args.seed, tmp_raw)
    normalize_portrait(cutout_white_bg(Image.open(tmp_raw))).save(out_path)
    tmp_raw.unlink(missing_ok=True)
    print(f"[GENERATED & CUTOUT] -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
