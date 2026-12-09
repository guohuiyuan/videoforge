#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VideoForge MiniMax-H3 Dual-GPU Video Generation CLI (CodecOPSD Student /run_video_1).

Unified video generation & motion-transfer capability for VideoForge (`cap-aigc-media`).
Supports single-shot generation and dual-GPU parallel batch scheduling (concurrency=1 per GPU).

Endpoint lookup priority (never hardcoded, never echoed to logs):
  1. CLI --endpoint (repeatable)
  2. OS env MINIMAX_H3_ENDPOINTS (comma-separated) or MINIMAX_H3_A_URL / MINIMAX_H3_B_URL
  3. <repo>/keys.env -> <repo>/.env -> ~/.config/videoforge/keys.env
  4. Optional local doc path via MINIMAX_H3_DOC (or ~/CALL_MINIMAX_H3.md if present)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
VALID_FRAMES = (56, 73, 90, 124, 158, 243, 362)
VALID_SIZES = (
    "832 x 480",   # 9:16 portrait (height x width)
    "480 x 832",   # 16:9 landscape
    "736 x 416",   # compact portrait
    "416 x 736",   # compact landscape
    "576 x 1024",  # HD landscape
    "768 x 1344",  # high-res landscape
)
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv"}

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _read_env_file(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for raw_line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def _is_placeholder(val: str) -> bool:
    low = val.strip().lower()
    return (not low) or any(m in low for m in ("your-h3", "example.com", "placeholder", "xxxx"))


def _parse_endpoints_from_doc(doc_path: Path) -> list[tuple[str, str]]:
    if not doc_path.is_file():
        return []
    txt = doc_path.read_text(encoding="utf-8", errors="ignore")
    found: list[tuple[str, str]] = []
    for label, pattern in (
        ("H3-A", r"\|\s*H3-A 公网\s*\|\s*`([^`]+)`"),
        ("H3-B", r"\|\s*H3-B 公网\s*\|\s*`([^`]+)`"),
    ):
        m = re.search(pattern, txt)
        if m and m.group(1).strip().startswith(("http://", "https://")):
            found.append((label, m.group(1).strip()))
    return found


def resolve_endpoints(cli_endpoints: list[str] | None = None, doc_override: str = "") -> list[tuple[str, str]]:
    if cli_endpoints:
        return [(f"H3-{chr(65 + i)}", u.strip()) for i, u in enumerate(cli_endpoints) if u.strip()]

    # Check OS env first, then local key files
    sources: list[dict[str, str]] = [dict(os.environ)]
    for candidate in (
        REPO_ROOT / "keys.env",
        REPO_ROOT / ".env",
        Path.cwd() / "keys.env",
        Path.home() / ".config" / "videoforge" / "keys.env",
    ):
        if candidate.is_file():
            sources.append(_read_env_file(candidate))

    for src in sources:
        joined = src.get("MINIMAX_H3_ENDPOINTS", "").strip()
        if joined and not _is_placeholder(joined):
            urls = [u.strip() for u in joined.split(",") if u.strip() and not _is_placeholder(u)]
            if urls:
                return [(f"H3-{chr(65 + i)}", u) for i, u in enumerate(urls)]
        pair: list[tuple[str, str]] = []
        for label, key in (("H3-A", "MINIMAX_H3_A_URL"), ("H3-B", "MINIMAX_H3_B_URL")):
            val = src.get(key, "").strip()
            if val and not _is_placeholder(val):
                pair.append((label, val))
        if pair:
            return pair

    # Fallback: optional local private endpoint doc (path from env or ~/CALL_MINIMAX_H3.md)
    doc_candidates: list[Path] = []
    if doc_override:
        doc_candidates.append(Path(doc_override))
    env_doc = os.environ.get("MINIMAX_H3_DOC", "").strip()
    if env_doc:
        doc_candidates.append(Path(env_doc))
    doc_candidates.append(Path.home() / "CALL_MINIMAX_H3.md")
    for dp in doc_candidates:
        eps = _parse_endpoints_from_doc(dp)
        if eps:
            return eps

    raise RuntimeError(
        "No MiniMax-H3 endpoints configured. Set MINIMAX_H3_A_URL / MINIMAX_H3_B_URL in keys.env "
        "or pass --endpoint."
    )


def _gallery_item(path: Path) -> dict[str, Any]:
    from gradio_client import handle_file

    if not path.is_file():
        raise FileNotFoundError(f"Reference file not found: {path}")
    suffix = path.suffix.lower()
    if suffix in IMAGE_EXTS:
        return {"image": handle_file(str(path)), "caption": None}
    if suffix in VIDEO_EXTS:
        return {"video": handle_file(str(path)), "caption": None}
    raise ValueError(f"Unsupported reference file type: {path.suffix} ({path})")


def generate_shot(
    *,
    label: str,
    endpoint: str,
    shot_id: str,
    prompt: str,
    references: list[str],
    out_path: Path,
    size: str = "832 x 480",
    frames: int = 56,
    strategy: str = "priority",
    video_drop: float = 0.9,
    video_motion: float = 5.0,
    video_residual: float = 1.0,
    picture_motion: float = 4.0,
    picture_residual: float = 1.5,
    vlm: str = "threshold",
    vlm_scale: float = 0.25,
    seed: int = 42,
    audio: bool = False,
    teacher: bool = False,
    upload_timeout: float = 300.0,
    job_timeout: float = 1200.0,
) -> dict[str, Any]:
    from gradio_client import Client

    if frames not in VALID_FRAMES:
        raise ValueError(f"Invalid frames={frames}; must satisfy 17n+5 and be one of {VALID_FRAMES}")
    if size not in VALID_SIZES:
        raise ValueError(f"Invalid size={size!r}; expected one of {VALID_SIZES}")

    api_name = "/run_video" if teacher else "/run_video_1"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    print(f"[{label}] Submitting {shot_id} ({frames}f, {size}, {api_name})...", flush=True)

    client = Client(endpoint, verbose=False, httpx_kwargs={"timeout": upload_timeout})
    job = client.submit(
        prompt,
        [_gallery_item(Path(p)) for p in references],
        size,
        int(frames),
        strategy,
        float(video_drop),
        float(video_motion),
        float(video_residual),
        float(picture_motion),
        float(picture_residual),
        vlm,
        float(vlm_scale),
        int(seed),
        bool(audio),
        api_name=api_name,
    )
    result = job.result(timeout=job_timeout)
    slot = result[1] if teacher and len(result) > 1 and result[1] else result[0]
    if isinstance(slot, dict):
        val = slot.get("video") or slot.get("value") or slot
        video_path = val.get("path") if isinstance(val, dict) else val
    else:
        video_path = slot
    if not video_path or not Path(video_path).is_file():
        raise RuntimeError(f"[{label}] {shot_id} returned no local video file.")

    shutil.copy2(video_path, out_path)
    elapsed = round(time.time() - t0, 1)
    size_kb = round(out_path.stat().st_size / 1024, 1)
    print(f"[{label}] Done {shot_id} in {elapsed}s -> {out_path.name} ({size_kb} KB)", flush=True)
    return {
        "id": shot_id,
        "worker": label,
        "api": api_name,
        "frames": frames,
        "size": size,
        "seed": seed,
        "elapsed_sec": elapsed,
        "bytes": out_path.stat().st_size,
        "file": str(out_path.resolve()),
    }


def cmd_doctor(args: argparse.Namespace) -> int:
    import gradio_client
    import httpx

    ver = getattr(gradio_client, "__version__", "unknown")
    major = int(ver.split(".")[0]) if ver and ver[0].isdigit() else 0
    endpoints = resolve_endpoints(args.endpoint, args.doc)

    checks: list[dict[str, Any]] = []
    all_ok = major >= 2
    for label, url in endpoints:
        base = url.rstrip("/")
        item: dict[str, Any] = {"worker": label, "ok": False}
        try:
            r = httpx.get(f"{base}/gradio_api/info", timeout=15.0)
            if r.status_code == 200:
                eps = list((r.json().get("named_endpoints") or {}).keys())
                has_student = "/run_video_1" in eps
                item["ok"] = has_student
                item["http"] = 200
                item["has_student_api"] = has_student
            else:
                item["http"] = r.status_code
        except Exception as exc:
            item["error"] = f"{type(exc).__name__}"
        if not item["ok"]:
            all_ok = False
        checks.append(item)

    report = {
        "ok": all_ok,
        "gradio_client_version": ver,
        "gradio_client_compatible": major >= 2,
        "workers": checks,
    }
    if major < 2:
        report["hint"] = "Upgrade client for Gradio 6 (/gradio_api): pip install -U gradio_client"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


def cmd_generate(args: argparse.Namespace) -> int:
    endpoints = resolve_endpoints(args.endpoint, args.doc)
    idx = min(args.worker_index, len(endpoints) - 1)
    label, url = endpoints[idx]
    res = generate_shot(
        label=label,
        endpoint=url,
        shot_id=Path(args.out).stem,
        prompt=args.prompt,
        references=args.ref or [],
        out_path=Path(args.out),
        size=args.size,
        frames=args.frames,
        strategy=args.strategy,
        video_drop=args.video_drop,
        video_motion=args.video_motion,
        video_residual=args.video_residual,
        picture_motion=args.picture_motion,
        picture_residual=args.picture_residual,
        vlm=args.vlm,
        vlm_scale=args.vlm_scale,
        seed=args.seed,
        audio=args.audio,
        teacher=args.teacher,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec)
    shots = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    endpoints = resolve_endpoints(args.endpoint, args.doc)

    # Alternate shots across GPUs; each GPU runs strictly serially (concurrency=1 per instance)
    queues: dict[str, list[dict[str, Any]]] = {lbl: [] for lbl, _ in endpoints}
    for idx, s in enumerate(shots):
        lbl = endpoints[idx % len(endpoints)][0]
        queues[lbl].append(s)

    def _run_worker(label: str, url: str, worker_shots: list[dict[str, Any]]) -> list[dict[str, Any]]:
        done: list[dict[str, Any]] = []
        for s in worker_shots:
            shot_id = str(s["id"])
            dst = out_dir / f"{shot_id}.mp4"
            if args.skip_existing and dst.exists() and dst.stat().st_size > 8192:
                print(f"[{label}] Skipping existing {dst.name}", flush=True)
                done.append({"id": shot_id, "worker": label, "skipped": True, "file": str(dst.resolve())})
                continue
            done.append(
                generate_shot(
                    label=label,
                    endpoint=url,
                    shot_id=shot_id,
                    prompt=s["prompt"],
                    references=s.get("references") or [],
                    out_path=dst,
                    size=s.get("size", args.size),
                    frames=int(s.get("frames", args.frames)),
                    strategy=s.get("strategy", "priority"),
                    video_drop=float(s.get("video_drop", 0.9)),
                    video_motion=float(s.get("video_motion", 5.0)),
                    video_residual=float(s.get("video_residual", 1.0)),
                    picture_motion=float(s.get("picture_motion", 4.0)),
                    picture_residual=float(s.get("picture_residual", 1.5)),
                    vlm=s.get("vlm", "threshold"),
                    vlm_scale=float(s.get("vlm_scale", 0.25)),
                    seed=int(s.get("seed", 42)),
                    audio=bool(s.get("audio", False)),
                    teacher=bool(s.get("teacher", False)),
                )
            )
        return done

    t0 = time.time()
    all_results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(endpoints)) as pool:
        futs = [
            pool.submit(_run_worker, lbl, url, queues[lbl])
            for lbl, url in endpoints
            if queues[lbl]
        ]
        for fut in futs:
            all_results.extend(fut.result())

    order = {str(s["id"]): i for i, s in enumerate(shots)}
    all_results.sort(key=lambda r: order.get(str(r["id"]), 9999))
    manifest = out_dir / "h3_manifest.json"
    manifest.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Batch complete ({len(all_results)} shots in {time.time() - t0:.1f}s) -> {manifest}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="VideoForge MiniMax-H3 Dual-GPU CLI (Student CodecOPSD)")
    p.add_argument("--endpoint", action="append", default=[], help="Explicit H3 endpoint URL (repeatable; overrides env)")
    p.add_argument("--doc", default="", help="Optional private markdown doc containing H3 endpoint table")

    sub = p.add_subparsers(dest="cmd", required=True)

    sp_doc = sub.add_parser("doctor", help="Check Gradio client version and H3 worker availability")
    sp_doc.set_defaults(func=cmd_doctor)

    sp_gen = sub.add_parser("generate", help="Generate a single shot on one H3 worker")
    sp_gen.add_argument("--prompt", required=True, help="Prompt referencing <Picture 1>, <Video 1>, etc.")
    sp_gen.add_argument("--ref", action="append", default=[], help="Reference image/video path in prompt order (repeatable)")
    sp_gen.add_argument("-o", "--out", required=True, help="Output MP4 path")
    sp_gen.add_argument("--size", default="832 x 480", choices=VALID_SIZES, help="height x width (default 832 x 480 portrait)")
    sp_gen.add_argument("--frames", type=int, default=56, choices=VALID_FRAMES, help="Frames at 24fps (17n+5)")
    sp_gen.add_argument("--strategy", default="priority", choices=("default", "priority", "threshold"))
    sp_gen.add_argument("--video-drop", type=float, default=0.9)
    sp_gen.add_argument("--video-motion", type=float, default=5.0)
    sp_gen.add_argument("--video-residual", type=float, default=1.0)
    sp_gen.add_argument("--picture-motion", type=float, default=4.0)
    sp_gen.add_argument("--picture-residual", type=float, default=1.5)
    sp_gen.add_argument("--vlm", default="threshold", choices=("threshold", "dit", "off"))
    sp_gen.add_argument("--vlm-scale", type=float, default=0.25)
    sp_gen.add_argument("--seed", type=int, default=42)
    sp_gen.add_argument("--audio", action="store_true")
    sp_gen.add_argument("--teacher", action="store_true", help="Use slow Teacher /run_video instead of Student /run_video_1")
    sp_gen.add_argument("--worker-index", type=int, default=0, help="0 for H3-A, 1 for H3-B")
    sp_gen.add_argument("--json", action="store_true")
    sp_gen.set_defaults(func=cmd_generate)

    sp_bat = sub.add_parser("batch", help="Run multiple shots in parallel across H3-A and H3-B (1 serial queue per GPU)")
    sp_bat.add_argument("--spec", required=True, help="JSON list of {id, prompt, references, frames?, size?, seed?}")
    sp_bat.add_argument("--out-dir", required=True)
    sp_bat.add_argument("--size", default="832 x 480", choices=VALID_SIZES)
    sp_bat.add_argument("--frames", type=int, default=56, choices=VALID_FRAMES)
    sp_bat.add_argument("--skip-existing", action="store_true")
    sp_bat.set_defaults(func=cmd_batch)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"[minimax-h3] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
