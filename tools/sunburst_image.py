#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VideoForge Sunburst Image CLI (gpt-image-2.6-sunburst / Narra-Image & OpenAI-compatible).

Unified image generation capability for VideoForge (`cap-aigc-media`).
Supports text-to-image, reference image-to-image, transient moderation/429 retry,
and JSON manifest batch generation.

Credentials lookup priority (never hardcoded, never logged):
  1. CLI flags (--cookie / --api-key)
  2. OS environment (NARRA_SESSION_COOKIE / IMAGE_API_KEY / OPENAI_API_KEY)
  3. <repo>/keys.env -> <repo>/.env -> ~/.config/videoforge/keys.env -> ../shotcraft/.env
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE_URL = "https://draw.aliya.moe"
DEFAULT_MODEL = "gpt-image-2.6-sunburst"
VALID_ASPECT_RATIOS = ("9:16", "16:9", "1:1")

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _env_files() -> list[Path]:
    candidates = [
        REPO_ROOT / "keys.env",
        REPO_ROOT / ".env",
        Path.cwd() / "keys.env",
        Path.cwd() / ".env",
        Path.home() / ".config" / "videoforge" / "keys.env",
        REPO_ROOT.parent / "shotcraft" / ".env",
    ]
    ordered: list[Path] = []
    seen: set[Path] = set()
    for p in candidates:
        try:
            rp = p.resolve()
        except OSError:
            rp = p
        if rp not in seen:
            seen.add(rp)
            ordered.append(p)
    return ordered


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


def _lookup_setting(names: tuple[str, ...], cli_value: str | None = None, default: str = "") -> str:
    if cli_value and cli_value.strip():
        return cli_value.strip()
    for n in names:
        val = os.environ.get(n, "").strip()
        if val and "xxxx" not in val.lower() and "your_" not in val.lower():
            return val
    for path in _env_files():
        table = _read_env_file(path)
        for n in names:
            val = table.get(n, "").strip()
            if val and "xxxx" not in val.lower() and "your_" not in val.lower():
                return val
    return default


def _normalize_cookie(raw_cookie: str) -> str:
    val = raw_cookie.strip()
    if not val:
        return ""
    if val.lower().startswith("cookie:"):
        val = val.split(":", 1)[1].strip()
    if "=" not in val:
        return f"narra_session={val}"
    return val


def _prepare_ref_image(path_or_url: str, client: httpx.Client) -> tuple[str, bytes, str]:
    if path_or_url.startswith(("http://", "https://")):
        resp = client.get(path_or_url, headers={"User-Agent": "VideoForge/1.0"})
        resp.raise_for_status()
        raw = resp.content
        stem = Path(path_or_url.split("?")[0]).stem or "ref"
        suffix = Path(path_or_url.split("?")[0]).suffix.lower()
    else:
        p = Path(path_or_url)
        raw = p.read_bytes()
        stem = p.stem or "ref"
        suffix = p.suffix.lower()

    if suffix in (".png", ".jpg", ".jpeg"):
        mime = "image/png" if suffix == ".png" else "image/jpeg"
        return f"{stem}{suffix}", raw, mime

    from PIL import Image

    img = Image.open(BytesIO(raw))
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return f"{stem}.png", buf.getvalue(), "image/png"


def _build_narra_client(base_url: str, cookie: str) -> httpx.Client:
    base = base_url.rstrip("/")
    norm_cookie = _normalize_cookie(cookie)
    if not norm_cookie:
        raise ValueError("Missing NARRA_SESSION_COOKIE (set env var, keys.env, or --cookie).")
    return httpx.Client(
        base_url=base,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/134.0.0.0 Safari/537.36",
            "Cookie": norm_cookie,
            "Origin": base,
            "Referer": f"{base}/create",
        },
        timeout=60.0,
        follow_redirects=True,
    )


def _is_transient_error(status: int, body_text: str) -> bool:
    return (
        status == 429
        or "请求太频繁" in body_text
        or "内容审核暂时无法完成" in body_text
        or "稍后再试" in body_text
    )


def generate_narra_web(
    *,
    prompt: str,
    out_path: Path,
    refs: list[str],
    base_url: str,
    cookie: str,
    model: str,
    fallback_model: str,
    aspect_ratio: str,
    size: str,
    quality: str,
    output_format: str,
    moderation: str,
    retries: int,
    fallback_t2i: bool,
    timeout: float,
) -> dict[str, Any]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if aspect_ratio and aspect_ratio not in VALID_ASPECT_RATIOS:
        raise ValueError(f"Unsupported aspect_ratio={aspect_ratio!r}; expected one of {VALID_ASPECT_RATIOS}")

    models = [model]
    if fallback_model and fallback_model != model:
        models.append(fallback_model)

    modes: list[bool] = [True] if refs else [False]
    if refs and fallback_t2i:
        modes.append(False)

    last_err = ""
    with _build_narra_client(base_url, cookie) as client:
        prepared_refs: list[tuple[str, tuple[str, bytes, str]]] = []
        if refs:
            with httpx.Client(timeout=30.0, follow_redirects=True) as fetch_cli:
                for idx, ref in enumerate(refs[:16], start=1):
                    fname, content, mime = _prepare_ref_image(ref, fetch_cli)
                    prepared_refs.append(("referenceImages", (f"{idx:02d}_{fname}", content, mime)))

        for use_refs in modes:
            for model_name in models:
                for attempt in range(1, retries + 1):
                    if use_refs:
                        data_fields: dict[str, str] = {
                            "prompt": prompt,
                            "model": model_name,
                            "providerMode": "built_in",
                            "generationType": "image_to_image",
                            "size": size,
                            "quality": quality,
                            "outputFormat": output_format,
                            "moderation": moderation,
                        }
                        if aspect_ratio:
                            data_fields["aspectRatio"] = aspect_ratio
                        resp = client.post("/api/generate", data=data_fields, files=prepared_refs)
                    else:
                        payload: dict[str, Any] = {
                            "prompt": prompt,
                            "model": model_name,
                            "providerMode": "built_in",
                            "generationType": "text_to_image",
                            "count": 1,
                            "size": size,
                            "quality": quality,
                            "outputFormat": output_format,
                            "moderation": moderation,
                        }
                        if aspect_ratio:
                            payload["aspectRatio"] = aspect_ratio
                        resp = client.post("/api/generate", json=payload)

                    if resp.status_code >= 400:
                        last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                        if _is_transient_error(resp.status_code, resp.text) and attempt < retries:
                            wait = 16 if resp.status_code == 429 else 8 * attempt
                            print(f"[sunburst] transient error ({resp.status_code}), retry {attempt}/{retries} in {wait}s...", file=sys.stderr, flush=True)
                            time.sleep(wait)
                            continue
                        break

                    gen = (resp.json().get("data") or {}).get("generation") or {}
                    job_id = str(gen.get("id") or "")
                    if not job_id:
                        last_err = f"Missing job id: {resp.text[:250]}"
                        break

                    deadline = time.monotonic() + timeout
                    while gen.get("status") not in ("succeeded", "failed", "cancelled"):
                        if time.monotonic() >= deadline:
                            raise TimeoutError(f"Timed out waiting for job {job_id}")
                        time.sleep(2.5)
                        poll = client.get(f"/api/me/generations/{job_id}")
                        poll.raise_for_status()
                        gen = (poll.json().get("data") or {}).get("generation") or {}

                    if gen.get("status") != "succeeded":
                        last_err = f"Job {job_id} {gen.get('status')}: [{gen.get('errorCode')}] {gen.get('errorMessage')}"
                        break

                    images = gen.get("images") or []
                    if not images or not images[0].get("url"):
                        last_err = f"Job {job_id} returned no images"
                        break

                    full_url = urljoin(base_url.rstrip("/") + "/", str(images[0]["url"]))
                    img_resp = client.get(full_url)
                    img_resp.raise_for_status()
                    out_path.write_bytes(img_resp.content)
                    return {
                        "ok": True,
                        "backend": "narra_web",
                        "mode": "image_to_image" if use_refs else "text_to_image",
                        "job_id": job_id,
                        "model": str(gen.get("model") or model_name),
                        "actual_size": str(images[0].get("actualSize") or ""),
                        "duration_ms": gen.get("durationMs"),
                        "credits_spent": gen.get("creditsSpent"),
                        "file": str(out_path.resolve()),
                        "bytes": len(img_resp.content),
                    }
    raise RuntimeError(f"Sunburst image generation failed: {last_err}")


def generate_openai_compatible(
    *,
    prompt: str,
    out_path: Path,
    refs: list[str],
    base_url: str,
    api_key: str,
    model: str,
    size: str,
    quality: str,
    timeout: float,
) -> dict[str, Any]:
    if not api_key:
        raise ValueError("Missing IMAGE_API_KEY / OPENAI_API_KEY for openai_compatible backend.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    base = base_url.rstrip("/")
    with httpx.Client(headers={"Authorization": f"Bearer {api_key}"}, timeout=timeout, follow_redirects=True) as client:
        if refs:
            files_payload = []
            for idx, ref in enumerate(refs[:16], start=1):
                fname, content, mime = _prepare_ref_image(ref, client)
                files_payload.append(("image[]", (f"{idx:02d}_{fname}", content, mime)))
            resp = client.post(
                f"{base}/images/edits",
                data={"model": model, "prompt": prompt, "size": size, "quality": quality},
                files=files_payload,
            )
        else:
            resp = client.post(
                f"{base}/images/generations",
                json={"model": model, "prompt": prompt, "size": size, "quality": quality},
            )
        resp.raise_for_status()
        payload = resp.json()
        item = (payload.get("data") or [{}])[0]
        if item.get("b64_json"):
            raw = base64.b64decode(item["b64_json"])
        elif item.get("url"):
            dl = client.get(item["url"])
            dl.raise_for_status()
            raw = dl.content
        else:
            raise RuntimeError(f"Unexpected OpenAI-compatible image response: {payload}")
        out_path.write_bytes(raw)
        return {
            "ok": True,
            "backend": "openai_compatible",
            "mode": "image_to_image" if refs else "text_to_image",
            "model": model,
            "file": str(out_path.resolve()),
            "bytes": len(raw),
        }


def cmd_doctor(args: argparse.Namespace) -> int:
    base_url = _lookup_setting(("NARRA_BASE_URL",), args.base_url, DEFAULT_BASE_URL)
    cookie = _lookup_setting(("NARRA_SESSION_COOKIE",), args.cookie, "")
    model = _lookup_setting(("NARRA_MODEL",), args.model, DEFAULT_MODEL)
    report: dict[str, Any] = {
        "backend": args.backend,
        "base_url": base_url,
        "default_model": model,
        "cookie_configured": bool(cookie),
        "ok": False,
    }
    if not cookie:
        report["error"] = "NARRA_SESSION_COOKIE not configured"
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    try:
        with _build_narra_client(base_url, cookie) as client:
            r = client.get("/api/me")
            if r.status_code == 200:
                user = ((r.json().get("data") or {}).get("user")) or {}
                report["ok"] = True
                report["http"] = 200
                report["user"] = user.get("nickname") or user.get("id")
                report["credits"] = user.get("credits")
            else:
                report["http"] = r.status_code
                report["error"] = r.text[:200]
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def cmd_generate(args: argparse.Namespace) -> int:
    base_url = _lookup_setting(("NARRA_BASE_URL", "IMAGE_API_BASE_URL"), args.base_url, DEFAULT_BASE_URL)
    model = _lookup_setting(("NARRA_MODEL",), args.model, DEFAULT_MODEL)
    out_path = Path(args.out)

    if args.backend == "openai_compatible":
        api_key = _lookup_setting(("IMAGE_API_KEY", "OPENAI_API_KEY"), args.api_key, "")
        res = generate_openai_compatible(
            prompt=args.prompt,
            out_path=out_path,
            refs=args.ref or [],
            base_url=base_url,
            api_key=api_key,
            model=model,
            size=args.size,
            quality=args.quality,
            timeout=args.timeout,
        )
    else:
        cookie = _lookup_setting(("NARRA_SESSION_COOKIE",), args.cookie, "")
        res = generate_narra_web(
            prompt=args.prompt,
            out_path=out_path,
            refs=args.ref or [],
            base_url=base_url,
            cookie=cookie,
            model=model,
            fallback_model=args.fallback_model,
            aspect_ratio=args.aspect_ratio,
            size=args.size,
            quality=args.quality,
            output_format=args.output_format,
            moderation=args.moderation,
            retries=args.retries,
            fallback_t2i=args.fallback_t2i,
            timeout=args.timeout,
        )

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"{res['file']}  {res['bytes']/1024:.1f} KB  model={res['model']}  mode={res['mode']}")
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec)
    items = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base_url = _lookup_setting(("NARRA_BASE_URL",), args.base_url, DEFAULT_BASE_URL)
    cookie = _lookup_setting(("NARRA_SESSION_COOKIE",), args.cookie, "")

    results: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        shot_id = str(item.get("id") or f"img_{idx:02d}")
        out_file = out_dir / f"{shot_id}.{item.get('output_format', 'png')}"
        if args.skip_existing and out_file.exists() and out_file.stat().st_size > 2048:
            results.append({"id": shot_id, "skipped": True, "file": str(out_file.resolve())})
            continue
        res = generate_narra_web(
            prompt=item["prompt"],
            out_path=out_file,
            refs=item.get("references") or [],
            base_url=base_url,
            cookie=cookie,
            model=item.get("model") or args.model or DEFAULT_MODEL,
            fallback_model=item.get("fallback_model", args.fallback_model),
            aspect_ratio=item.get("aspect_ratio", args.aspect_ratio),
            size=item.get("size", "auto"),
            quality=item.get("quality", "auto"),
            output_format=item.get("output_format", "png"),
            moderation=item.get("moderation", "auto"),
            retries=args.retries,
            fallback_t2i=bool(item.get("fallback_t2i", args.fallback_t2i)),
            timeout=args.timeout,
        )
        res["id"] = shot_id
        results.append(res)
        print(f"[{idx}/{len(items)}] {shot_id} -> {out_file.name} ({res['bytes']/1024:.1f} KB)", flush=True)
        if idx < len(items) and args.delay > 0:
            time.sleep(args.delay)

    manifest = out_dir / "sunburst_manifest.json"
    manifest.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Batch complete ({len(results)} items) -> {manifest}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="VideoForge Sunburst Image CLI (gpt-image-2.6-sunburst)")
    p.add_argument("--backend", choices=("narra_web", "openai_compatible"), default="narra_web")
    p.add_argument("--base-url", default="")
    p.add_argument("--cookie", default="")
    p.add_argument("--api-key", default="")
    p.add_argument("--model", default=DEFAULT_MODEL)

    sub = p.add_subparsers(dest="cmd", required=True)

    sp_doc = sub.add_parser("doctor", help="Verify login session and credit balance")
    sp_doc.set_defaults(func=cmd_doctor)

    sp_gen = sub.add_parser("generate", help="Generate a single image (text-to-image or image-to-image)")
    sp_gen.add_argument("--prompt", required=True)
    sp_gen.add_argument("-o", "--out", required=True)
    sp_gen.add_argument("--ref", action="append", default=[], help="Reference image path or URL (repeatable)")
    sp_gen.add_argument("--aspect-ratio", default="9:16", choices=("9:16", "16:9", "1:1", ""))
    sp_gen.add_argument("--size", default="auto")
    sp_gen.add_argument("--quality", default="auto")
    sp_gen.add_argument("--output-format", default="png", choices=("png", "jpeg", "webp"))
    sp_gen.add_argument("--moderation", default="auto", choices=("auto", "low"))
    sp_gen.add_argument("--fallback-model", default="")
    sp_gen.add_argument("--fallback-t2i", action="store_true", help="Fallback to text_to_image if i2i moderation fails")
    sp_gen.add_argument("--retries", type=int, default=3)
    sp_gen.add_argument("--timeout", type=float, default=200.0)
    sp_gen.add_argument("--json", action="store_true")
    sp_gen.set_defaults(func=cmd_generate)

    sp_bat = sub.add_parser("batch", help="Generate a batch of images from a JSON manifest")
    sp_bat.add_argument("--spec", required=True, help="JSON list of {id, prompt, references?, aspect_ratio?, model?}")
    sp_bat.add_argument("--out-dir", required=True)
    sp_bat.add_argument("--aspect-ratio", default="9:16", choices=("9:16", "16:9", "1:1", ""))
    sp_bat.add_argument("--fallback-model", default="")
    sp_bat.add_argument("--fallback-t2i", action="store_true")
    sp_bat.add_argument("--retries", type=int, default=3)
    sp_bat.add_argument("--delay", type=float, default=6.0, help="Cooldown seconds between requests")
    sp_bat.add_argument("--skip-existing", action="store_true")
    sp_bat.add_argument("--timeout", type=float, default=200.0)
    sp_bat.set_defaults(func=cmd_batch)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"[sunburst] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
