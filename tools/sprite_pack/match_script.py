#!/usr/bin/env python3
"""
QQ-Show style semantic router: maps each narration line in a script to the best
character sprite, micro-motion, and SFX from a character pack's manifest.json.

Matching priority:
  1. Latent Audio inline emotion/breath tags: [叹气], [轻笑], [惊呼], [喊叫]...
  2. Chinese/English semantic triggers defined in manifest.json (with negation
     & contrastive "不是A，而是/是B" filtering so inverted context isn't misrouted)
  3. Punctuation / rhetoric cues (? / ！ / 代码命令)
  4. Anti-monotony penalty so consecutive beats feel lively instead of frozen

Duration estimation note:
  Uses a segmented model calibrated on a 26-line Chinese+English tech narration
  benchmark (CJK chars / length-weighted English identifiers / punctuation pauses),
  avoiding the ~18% systematic overestimation of counting English letters as CJK.
  IMPORTANT: When real TTS audio exists, ALWAYS prefer the actual audio duration
  (`duration_ms` / `ffprobe`) over this pre-TTS estimate.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

AUDIO_TAG_RE = re.compile(r"\[[^\]]+\]")
EN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_.\-]*")
CJK_OR_DIGIT_RE = re.compile(r"[\u4e00-\u9fff0-9]")
PUNCT_PAUSE_RE = re.compile(r"[，。！？；：、,.!?;:—…（）()「」『』《》]+")

NEGATION_PREFIXES = ("不", "没", "无", "别", "非", "未")
CONTRASTIVE_NEG_TRIGGERS = ("不是", "不用", "不需要", "没必要")


def estimate_duration_sec(
    text: str,
    cn_cps: float = 4.2,
    en_sec: float = 0.55,
    punct_sec: float = 0.25,
    base_sec: float = -0.10,
    min_sec: float = 1.8,
) -> float:
    """Estimate narration duration in seconds using a segmented CN/EN/punctuation model.

    Calibrated on 26 bilingual Chinese+English tech narration lines (GitHub repo explainer):
      - CJK chars & digits at `cn_cps` chars/sec (default 4.2)
      - English identifiers/words tokenized by `[A-Za-z][A-Za-z0-9_.-]*` with mild
        length weighting `0.60 + 0.08 * min(len(word), 10)` (avg 1.0x at 5 letters)
      - Punctuation pauses weighted by `punct_sec` (default 0.25s)
      - Constant intercept `base_sec` (default -0.10s) and floor `min_sec` (default 1.8s)
    """
    clean = AUDIO_TAG_RE.sub("", text).strip()
    en_tokens = EN_TOKEN_RE.findall(clean)
    no_en = EN_TOKEN_RE.sub(" ", clean)
    cn_chars = len(CJK_OR_DIGIT_RE.findall(no_en))
    punct_count = len(PUNCT_PAUSE_RE.findall(no_en))

    en_time = sum(en_sec * (0.60 + 0.08 * min(len(tok), 10)) for tok in en_tokens)
    est = cn_chars / cn_cps + en_time + punct_count * punct_sec + base_sec
    return round(max(min_sec, est), 2)


def _trigger_is_negated(lower: str, kw: str) -> bool:
    """Return True if every occurrence of `kw` in `lower` is negated or contrastively inverted."""
    kw_low = kw.lower()
    if kw_low not in lower:
        return False

    # Contrastive setup: "不是A，而是/是B" or "不用A，直接/就能B" (affirmative main clause)
    if kw_low in CONTRASTIVE_NEG_TRIGGERS:
        if re.search(
            rf"{re.escape(kw_low)}[^，,。！？!?]{{1,24}}[，,；;]\s*(?:而是|是|直接|就能|还|而且|更是)",
            lower,
        ):
            return True

    start = 0
    while True:
        i = lower.find(kw_low, start)
        if i < 0:
            return True
        prefix = lower[max(0, i - 2) : i]
        if not any(prefix.endswith(n) for n in NEGATION_PREFIXES):
            return False  # at least one non-negated occurrence
        start = i + 1


def route_lines(
    lines: list[str],
    manifest: dict,
    fps: int = 30,
    *,
    cn_cps: float = 4.2,
    en_sec: float = 0.55,
    punct_sec: float = 0.25,
    base_sec: float = -0.10,
    min_sec: float = 1.8,
) -> dict:
    sprites = manifest.get("sprites", [])
    if not sprites:
        raise ValueError("manifest.json has no sprites")

    recent_ids: list[str] = []
    scenes = []

    for idx, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line:
            continue
        lower = line.lower()
        tags_found = AUDIO_TAG_RE.findall(line)
        clean_text = AUDIO_TAG_RE.sub("", line).strip()

        best_sprite = None
        best_score = -999.0
        best_reasons: list[str] = []
        beat_negated: list[str] = []

        for sp in sprites:
            score = 0.0
            reasons: list[str] = []

            # 1. Exact Latent Audio [气声] tag match (strongest signal)
            for tag in tags_found:
                if tag in sp.get("audio_tags", []):
                    score += 12.0
                    reasons.append(f"audio_tag:{tag}")

            # 2. Keyword trigger match (with negation & contrastive context filter)
            for kw in sp.get("triggers", []):
                if kw.lower() in lower:
                    if _trigger_is_negated(lower, kw):
                        reasons.append(f"trigger_negated:{kw}")
                        beat_negated.append(f"{sp['id']}:{kw}")
                        continue
                    score += 5.0 + min(len(kw), 4) * 0.5
                    reasons.append(f"trigger:{kw}")

            # 3. Structural / punctuation cues
            emotions = set(sp.get("emotions", []))
            if idx == 1 and ("greeting" in emotions or "happy" in emotions):
                score += 2.5
                reasons.append("opening_hook")
            if idx == len(lines) and ("outro" in emotions or "cta" in emotions):
                score += 3.0
                reasons.append("closing_beat")
            if ("?" in line or "？" in line) and ("curious" in emotions or "thinking" in emotions):
                score += 2.8
                reasons.append("question_mark")
            if ("!" in line or "！" in line) and ("shocked" in emotions or "angry" in emotions or "excited" in emotions):
                score += 1.6
                reasons.append("exclamation")
            if any(tok in lower for tok in ("npx ", "git ", "pip ", "python ", "npm ", "cli", "github")):
                if "coding" in emotions or "explain" in emotions:
                    score += 2.2
                    reasons.append("code_cue")

            # 4. Anti-monotony: softly discourage repeating the exact same pose back-to-back
            if recent_ids and recent_ids[-1] == sp["id"]:
                score -= 2.5
            if len(recent_ids) >= 2 and recent_ids[-2] == sp["id"]:
                score -= 1.0

            if score > best_score:
                best_score = score
                best_sprite = sp
                best_reasons = reasons

        if best_sprite is None or best_score <= 0:
            # Rotate gracefully across available sprites if no keyword hit
            fallback_idx = (idx - 1) % len(sprites)
            best_sprite = sprites[fallback_idx]
            if best_sprite["id"] == (recent_ids[-1] if recent_ids else None):
                best_sprite = sprites[(fallback_idx + 1) % len(sprites)]
            best_reasons = [f"fallback_rotate({best_sprite['id']})"]

        recent_ids.append(best_sprite["id"])
        dur_sec = estimate_duration_sec(
            line,
            cn_cps=cn_cps,
            en_sec=en_sec,
            punct_sec=punct_sec,
            base_sec=base_sec,
            min_sec=min_sec,
        )
        beat_entry = {
            "index": idx,
            "raw_text": line,
            "subtitle_zh": clean_text,
            "audio_tags": tags_found,
            "duration_sec": dur_sec,
            "duration_frames": int(round(dur_sec * fps)),
            "pose": best_sprite["id"],
            "pose_label": best_sprite.get("label", best_sprite["id"]),
            "sprite_file": best_sprite["file"],
            "motion": best_sprite.get("default_motion", "pop_in"),
            "sfx": best_sprite.get("default_sfx", "pop"),
            "match_score": round(best_score, 2),
            "match_reasons": best_reasons,
        }
        if beat_negated:
            beat_entry["negated_triggers"] = beat_negated
        scenes.append(beat_entry)

    total_frames = sum(s["duration_frames"] for s in scenes)
    return {
        "character": manifest.get("character", {}),
        "fps": fps,
        "duration_model": {
            "type": "segmented_cn_en_punct",
            "cn_cps": cn_cps,
            "en_sec": en_sec,
            "punct_sec": punct_sec,
            "base_sec": base_sec,
            "min_sec": min_sec,
            "note": "Pre-TTS estimate calibrated on 26 bilingual tech narration lines; prefer real audio duration (duration_ms/ffprobe) whenever TTS is generated.",
        },
        "total_frames": total_frames,
        "total_sec": round(total_frames / fps, 2),
        "beats": scenes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Route script lines to character sprites/motions/SFX")
    parser.add_argument("--manifest", required=True, help="Path to character manifest.json")
    parser.add_argument("--script", required=True, help="Plain text script (one sentence per line)")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--cn-cps", type=float, default=4.2, help="Chinese chars/sec (default: 4.2)")
    parser.add_argument("--en-sec", type=float, default=0.55, help="Base sec per English token (default: 0.55)")
    parser.add_argument("--punct-sec", type=float, default=0.25, help="Sec per punctuation pause (default: 0.25)")
    parser.add_argument("--base-sec", type=float, default=-0.10, help="Constant duration intercept in sec (default: -0.10)")
    parser.add_argument("--min-sec", type=float, default=1.8, help="Minimum beat duration in sec (default: 1.8)")
    parser.add_argument("-o", "--out", default="", help="Optional output JSON file")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8-sig"))
    raw_lines = [ln for ln in Path(args.script).read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    result = route_lines(
        raw_lines,
        manifest,
        fps=args.fps,
        cn_cps=args.cn_cps,
        en_sec=args.en_sec,
        punct_sec=args.punct_sec,
        base_sec=args.base_sec,
        min_sec=args.min_sec,
    )

    text_out = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text_out, encoding="utf-8")
        print(f"Routed {len(result['beats'])} beats ({result['total_sec']}s) -> {args.out}")
    else:
        print(text_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
