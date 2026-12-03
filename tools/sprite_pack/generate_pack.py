#!/usr/bin/env python3
"""
Serial character sprite pack generator powered by latent-media (latent.moe).

Supports two consistency-first modes verified for pure text-to-image:
  - grid_2x2:    1024x1024 2x2 expression sheet (highest consistency, 4 poses/call)
  - single_seed: 1024x1024 single sprite with locked DNA + locked seed (HD + rerollable)

v2.0 upgrades:
  - 24 standard poses across 6 grid groups (core=12, extended=12, all=24)
  - Auto-loads saved reference/dna_spec.json when --dna is omitted (easy pack extension!)
  - Merges pack/custom_slots.json on top of presets/pose_slots.json for per-video custom sprites
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TOOL_DIR.parent.parent
LATENT_SCRIPT = TOOL_DIR.parent / "latent_media.py"
PRESETS_FILE = TOOL_DIR / "presets" / "pose_slots.json"
NEG_FILE = TOOL_DIR / "presets" / "negative_base.txt"


def _is_placeholder(val: str) -> bool:
    low = val.strip().lower()
    if not low:
        return True
    if any(m in low for m in ("xxxx", "your_", "example", "placeholder", "changeme")):
        return True
    body = val.split("_", 2)[-1] if val.count("_") >= 2 else val
    return len(body) >= 8 and any(ch * 8 in body for ch in set(body))


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and not _is_placeholder(v) and k not in os.environ:
            os.environ[k] = v


def load_negatives() -> tuple[str, str]:
    single_lines: list[str] = []
    grid_lines: list[str] = []
    section = None
    for raw in NEG_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# SINGLE_NEGATIVE"):
            section = "single"
            continue
        if line.startswith("# GRID_NEGATIVE"):
            section = "grid"
            continue
        if line.startswith("#"):
            continue
        if section == "single":
            single_lines.append(line)
        elif section == "grid":
            grid_lines.append(line)
    return ", ".join(single_lines), ", ".join(grid_lines)


def ensure_bg_tag(dna: str, bg: str) -> str:
    lower = dna.lower()
    if "background" in lower:
        return dna
    if bg == "green":
        return f"{dna}, simple background, solid chroma key green background"
    return f"{dna}, simple background, solid white background"


def merge_presets(base_presets: dict, custom_path: Path) -> dict:
    if not custom_path.exists():
        return base_presets
    custom = json.loads(custom_path.read_text(encoding="utf-8"))
    merged = {
        **base_presets,
        "group_bundles": {**base_presets.get("group_bundles", {}), **custom.get("group_bundles", {})},
        "grid_groups": {**base_presets.get("grid_groups", {}), **custom.get("grid_groups", {})},
        "slots": {**base_presets.get("slots", {}), **custom.get("slots", {})},
    }
    return merged


def run_latent_image(
    prompt: str,
    negative: str,
    out_dir: Path,
    stem: str,
    seed: int,
    resolution: str,
    steps: int,
    sampler: str,
    scheduler: str,
    dry_run: bool,
) -> dict:
    cmd = [
        sys.executable,
        str(LATENT_SCRIPT),
        "image",
        "--prompt",
        prompt,
        "--negative",
        negative,
        "--resolution",
        resolution,
        "--steps",
        str(steps),
        "--sampler",
        sampler,
        "--scheduler",
        scheduler,
        "--seed",
        str(seed),
        "-o",
        str(out_dir),
        "--name",
        stem,
        "--json",
    ]
    if dry_run:
        print(f"[DRY-RUN] {stem} (seed={seed}, res={resolution})")
        print(f"  prompt:   {prompt}")
        print(f"  negative: {negative}\n")
        return {"stem": stem, "dry_run": True, "seed": seed, "prompt": prompt}

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        print(proc.stderr or proc.stdout, file=sys.stderr)
        raise RuntimeError(f"latent.py failed for {stem} (exit {proc.returncode})")
    data = json.loads(proc.stdout.strip())
    data["stem"] = stem
    print(f"[OK] {stem} -> {data.get('file')} ({data.get('width')}x{data.get('height')}, seed={data.get('seed')})")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate or extend a consistent character sprite pack via latent.moe")
    parser.add_argument("--name", required=True, help="Character pack folder name under public/characters/")
    parser.add_argument("--dna", default="", help="Immutable Danbooru-style character DNA tags (omit to reuse reference/dna_spec.json)")
    parser.add_argument("--mode", choices=["grid_2x2", "single_seed"], default="grid_2x2")
    parser.add_argument("--groups", default="", help="Group bundle (core/extended/all) or comma-separated grid groups")
    parser.add_argument("--only", default="", help="Comma-separated slot IDs for single_seed mode")
    parser.add_argument("--seed", type=int, default=None, help="Base seed to lock character identity (omit to reuse dna_spec.json)")
    parser.add_argument("--seed-offset", type=int, default=0, help="Added to base seed (handy for single rerolls)")
    parser.add_argument("--bg", choices=["white", "green"], default="", help="Solid backdrop color")
    parser.add_argument("--resolution", choices=["square", "portrait", "landscape"], default="")
    parser.add_argument("--steps", type=int, default=None)
    parser.add_argument("--sampler", default="", choices=["", "euler", "res_multistep", "er_sde"])
    parser.add_argument("--scheduler", default="", choices=["", "sgm_uniform", "beta", "beta57", "linear_quadratic"])
    parser.add_argument("--force", action="store_true", help="Archive existing raw images and regenerate")
    parser.add_argument("--ref-image", default="", help="Optional reference image path to preserve in reference/")
    parser.add_argument("--extra-negative", default="", help="Extra negative prompt terms appended to base negative")
    parser.add_argument("--notes", default="", help="Optional character design / reverse-prompt notes for dna_spec.json")
    parser.add_argument("--dry-run", action="store_true", help="Print prompts without calling API")
    args = parser.parse_args()

    load_env_file(PROJECT_ROOT / "keys.env")
    load_env_file(PROJECT_ROOT / ".agents" / "skills" / "latent-media" / "keys.env")
    load_env_file(Path.home() / ".config" / "latent" / "keys.env")
    if not args.dry_run and not os.environ.get("LATENT_IMAGE_KEY"):
        print("Error: LATENT_IMAGE_KEY not found (or still a placeholder) in environment or keys.env", file=sys.stderr)
        return 1

    pack_dir = PROJECT_ROOT / "public" / "characters" / args.name
    raw_dir = pack_dir / "raw"
    archive_dir = raw_dir / "archive"
    ref_dir = pack_dir / "reference"
    trace_dir = pack_dir / "trace"
    dna_spec_path = ref_dir / "dna_spec.json"

    existing_spec = json.loads(dna_spec_path.read_text(encoding="utf-8")) if dna_spec_path.exists() else {}

    dna = args.dna.strip() or existing_spec.get("dna", "").strip()
    if not dna:
        print("Error: --dna is required when reference/dna_spec.json does not exist yet.", file=sys.stderr)
        return 1

    bg = args.bg or existing_spec.get("bg") or "white"
    base_seed = args.seed if args.seed is not None else int(existing_spec.get("base_seed", 20261126))
    resolution = args.resolution or existing_spec.get("resolution") or "square"
    steps = args.steps if args.steps is not None else int(existing_spec.get("steps", 10))
    sampler = args.sampler or existing_spec.get("sampler") or "euler"
    scheduler = args.scheduler or existing_spec.get("scheduler") or "sgm_uniform"

    base_presets = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
    presets = merge_presets(base_presets, pack_dir / "custom_slots.json")

    default_neg_single, default_neg_grid = load_negatives()
    neg_single = existing_spec.get("negative_single") or default_neg_single
    neg_grid = existing_spec.get("negative_grid") or default_neg_grid
    if args.extra_negative.strip():
        extra = args.extra_negative.strip().strip(",")
        if extra not in neg_single:
            neg_single = f"{neg_single}, {extra}"
        if extra not in neg_grid:
            neg_grid = f"{neg_grid}, {extra}"

    if existing_spec and not args.dna.strip():
        print(f"[DNA] Reusing locked DNA & negatives from {dna_spec_path} (seed={base_seed})")

    if not args.dry_run:
        raw_dir.mkdir(parents=True, exist_ok=True)
        ref_dir.mkdir(parents=True, exist_ok=True)
        trace_dir.mkdir(parents=True, exist_ok=True)
        if args.ref_image:
            ref_src = Path(args.ref_image)
            if ref_src.is_file():
                ref_dst = ref_dir / f"ref_source{ref_src.suffix.lower() or '.png'}"
                shutil.copy2(ref_src, ref_dst)
                print(f"[REF] Preserved reference image -> {ref_dst}")

    now_iso = datetime.datetime.now().isoformat(timespec="seconds")
    if not args.dry_run:
        dna_spec = {
            "name": args.name,
            "updated_at": now_iso,
            "dna": dna,
            "bg": bg,
            "mode": args.mode,
            "base_seed": base_seed,
            "steps": steps,
            "sampler": sampler,
            "scheduler": scheduler,
            "resolution": resolution,
            "negative_single": neg_single,
            "negative_grid": neg_grid,
            "notes": args.notes or existing_spec.get("notes", ""),
        }
        dna_spec_path.write_text(json.dumps(dna_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    log_path = pack_dir / "generation_log.json"
    trace_jsonl = trace_dir / "generation_trace.jsonl"
    log_data = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {"name": args.name, "dna": dna, "runs": []}
    log_data["dna"] = dna
    log_data["base_seed"] = base_seed

    dna_full = ensure_bg_tag(dna.rstrip(","), bg)
    seed_to_use = base_seed + args.seed_offset

    tasks: list[tuple[str, str, str]] = []
    if args.mode == "grid_2x2":
        all_groups = presets["grid_groups"]
        bundles = presets.get("group_bundles", {})
        raw_tokens = [g.strip() for g in args.groups.split(",") if g.strip()]
        if not raw_tokens:
            chosen = bundles.get("core", list(all_groups.keys()))
        else:
            chosen = []
            for tok in raw_tokens:
                if tok in bundles:
                    chosen.extend(bundles[tok])
                else:
                    chosen.append(tok)
        for g in chosen:
            if g not in all_groups:
                print(f"Unknown grid group: {g}. Available groups: {list(all_groups.keys())}, bundles: {list(bundles.keys())}", file=sys.stderr)
                return 1
            gp = all_groups[g]["grid_prompt"]
            if bg == "green":
                gp = gp.replace("white background", "solid chroma key green background")
            prompt = f"{gp}, {dna_full}"
            tasks.append((g, prompt, neg_grid))
    else:
        all_slots = presets["slots"]
        chosen = [s.strip() for s in args.only.split(",") if s.strip()] or list(all_slots.keys())
        for s in chosen:
            if s not in all_slots:
                print(f"Unknown slot: {s}. Available: {list(all_slots.keys())}", file=sys.stderr)
                return 1
            tail = all_slots[s]["prompt_tail"]
            prompt = f"{dna_full}, centered, {tail}"
            tasks.append((s, prompt, neg_single))

    for stem, prompt, negative in tasks:
        existing = [p for p in raw_dir.glob(f"{stem}.*") if p.is_file()]
        if existing and not args.force and not args.dry_run:
            print(f"[SKIP] {stem} already exists ({existing[0].name}); pass --force to regenerate.")
            continue
        if existing and args.force and not args.dry_run:
            archive_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            for old_f in existing:
                dst = archive_dir / f"{old_f.stem}_{stamp}{old_f.suffix}"
                shutil.move(str(old_f), str(dst))
                print(f"[ARCHIVE] Preserved previous attempt -> {dst.name}")
        res = run_latent_image(
            prompt=prompt,
            negative=negative,
            out_dir=raw_dir,
            stem=stem,
            seed=seed_to_use,
            resolution=resolution,
            steps=steps,
            sampler=sampler,
            scheduler=scheduler,
            dry_run=args.dry_run,
        )
        if not args.dry_run:
            trace_entry = {
                **res,
                "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "mode": args.mode,
                "prompt": prompt,
                "negative": negative,
                "requested_seed": seed_to_use,
                "steps": steps,
                "sampler": sampler,
                "scheduler": scheduler,
                "resolution": resolution,
            }
            log_data["runs"].append(trace_entry)
            log_path.write_text(json.dumps(log_data, ensure_ascii=False, indent=2), encoding="utf-8")
            with trace_jsonl.open("a", encoding="utf-8") as tf:
                tf.write(json.dumps(trace_entry, ensure_ascii=False) + "\n")

    print(f"\nDone. Next step:\n  python .agents/skills/video-sprite-pack/scripts/process_sprites.py --pack public/characters/{args.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
