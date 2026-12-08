#!/usr/bin/env python3
"""
Copyright & License Registry for all 12 media-scout sources (AGPL-3.0).
Every search result automatically carries its site's verified license metadata.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class LicenseInfo:
    site_id: str
    display_name: str
    media_type: str  # video | image | sfx
    homepage: str
    license_name: str
    license_url: str
    commercial_ok: bool
    attribution_required: bool
    risk_badge: str  # "FREE_COMMERCIAL" | "NON_COMMERCIAL" | "RIGHTS_RESERVED"
    summary_zh: str
    captae_compatible: bool


LICENSES: dict[str, LicenseInfo] = {
    # ─────────────────────────── VIDEO (6) ───────────────────────────
    "33_agilestudio": LicenseInfo(
        site_id="33_agilestudio",
        display_name="33台词 (33.agilestudio.cn)",
        media_type="video",
        homepage="https://33.agilestudio.cn/",
        license_name="Third-Party Film/TV Copyright (Fair Use / Review Only)",
        license_url="https://33.agilestudio.cn/",
        commercial_ok=False,
        attribution_required=True,
        risk_badge="RIGHTS_RESERVED",
        summary_zh="影视剧原片台词片段，版权归原影视出品方所有；仅限学习、评论/合理引用（极短片段），不可直接商用买断。",
        captae_compatible=True,
    ),
    "pixabay_video": LicenseInfo(
        site_id="pixabay_video",
        display_name="Pixabay Videos",
        media_type="video",
        homepage="https://pixabay.com/videos/",
        license_name="Pixabay Content License",
        license_url="https://pixabay.com/service/license-summary/",
        commercial_ok=True,
        attribution_required=False,
        risk_badge="FREE_COMMERCIAL",
        summary_zh="免费可商用、无需署名；禁止原样二次售卖素材本身，或暗示画面中人物/品牌为你背书。",
        captae_compatible=True,
    ),
    "pexels_video": LicenseInfo(
        site_id="pexels_video",
        display_name="Pexels Videos",
        media_type="video",
        homepage="https://www.pexels.com/videos/",
        license_name="Pexels License",
        license_url="https://www.pexels.com/license/",
        commercial_ok=True,
        attribution_required=False,
        risk_badge="FREE_COMMERCIAL",
        summary_zh="免费可商用、无需署名；禁止原样转售素材或用于贬损出镜人物的场景。",
        captae_compatible=True,
    ),
    "mixkit_video": LicenseInfo(
        site_id="mixkit_video",
        display_name="Mixkit Stock Video",
        media_type="video",
        homepage="https://mixkit.co/free-stock-video/",
        license_name="Mixkit Stock Video Free License",
        license_url="https://mixkit.co/license/#videoFree",
        commercial_ok=True,
        attribution_required=False,
        risk_badge="FREE_COMMERCIAL",
        summary_zh="免费可商用、无需署名，可用于 YouTube/B站/社交媒体与商业视频；禁止转售原始素材包。",
        captae_compatible=True,
    ),
    "bilibili": LicenseInfo(
        site_id="bilibili",
        display_name="Bilibili (哔哩哔哩)",
        media_type="video",
        homepage="https://www.bilibili.com/",
        license_name="Uploader Copyright (All Rights Reserved unless licensed)",
        license_url="https://www.bilibili.com/protocal/licence.html",
        commercial_ok=False,
        attribution_required=True,
        risk_badge="RIGHTS_RESERVED",
        summary_zh="视频版权归 UP 主或原版权方所有；用于解说/科普需遵循合理引用（短片段+评论改造）或取得作者授权。",
        captae_compatible=True,
    ),
    "youtube": LicenseInfo(
        site_id="youtube",
        display_name="YouTube",
        media_type="video",
        homepage="https://www.youtube.com/",
        license_name="Standard YouTube License (or CC-BY when marked)",
        license_url="https://www.youtube.com/t/terms",
        commercial_ok=False,
        attribution_required=True,
        risk_badge="RIGHTS_RESERVED",
        summary_zh="默认 Standard YouTube License（保留所有权利）；仅标注 Creative Commons (CC-BY) 的视频可署名复用，其余需授权或合理引用。",
        captae_compatible=True,
    ),
    # ─────────────────────────── IMAGE (4) ───────────────────────────
    "cleanpng": LicenseInfo(
        site_id="cleanpng",
        display_name="CleanPNG",
        media_type="image",
        homepage="https://www.cleanpng.com/",
        license_name="CleanPNG Personal / Non-Commercial Use Only",
        license_url="https://www.cleanpng.com/terms.html",
        commercial_ok=False,
        attribution_required=False,
        risk_badge="NON_COMMERCIAL",
        summary_zh="透明底免抠 PNG，官方条款限定仅限个人非商业用途；商用项目请勿直接使用。",
        captae_compatible=False,
    ),
    "pngimg": LicenseInfo(
        site_id="pngimg",
        display_name="PNGImg",
        media_type="image",
        homepage="https://pngimg.com/",
        license_name="Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0)",
        license_url="https://pngimg.com/license",
        commercial_ok=False,
        attribution_required=True,
        risk_badge="NON_COMMERCIAL",
        summary_zh="遵循 CC BY-NC 4.0 协议，仅限非商业用途且建议署名；不可直接用于商业广告。",
        captae_compatible=False,
    ),
    "soogif": LicenseInfo(
        site_id="soogif",
        display_name="SOOGIF 动图",
        media_type="image",
        homepage="https://www.soogif.com/",
        license_name="Platform / Original Creator Copyright (Check Commercial Rights)",
        license_url="https://www.soogif.com/",
        commercial_ok=False,
        attribution_required=True,
        risk_badge="RIGHTS_RESERVED",
        summary_zh="中文动图与表情包搜索引擎，许多动图源自影视/综艺/IP，个人娱乐可用，商用/品牌投放需单独核查或购买授权。",
        captae_compatible=False,
    ),
    "weshine": LicenseInfo(
        site_id="weshine",
        display_name="闪萌 WeShine",
        media_type="image",
        homepage="https://www.weshineapp.com/",
        license_name="Platform / IP Copyright (Commercial License Required)",
        license_url="https://www.weshineapp.com/",
        commercial_ok=False,
        attribution_required=True,
        risk_badge="RIGHTS_RESERVED",
        summary_zh="中文表情包与动图平台，含大量签约原创 IP 与影视动图；商用需联系平台或 IP 方授权。",
        captae_compatible=False,
    ),
    # ──────────────────────────── SFX (2) ────────────────────────────
    "pixabay_sfx": LicenseInfo(
        site_id="pixabay_sfx",
        display_name="Pixabay Sound Effects",
        media_type="sfx",
        homepage="https://pixabay.com/sound-effects/",
        license_name="Pixabay Content License",
        license_url="https://pixabay.com/service/license-summary/",
        commercial_ok=True,
        attribution_required=False,
        risk_badge="FREE_COMMERCIAL",
        summary_zh="免费可商用音效、无需署名；禁止把原音效打包转售或注册 Content ID。",
        captae_compatible=True,
    ),
    "mixkit_sfx": LicenseInfo(
        site_id="mixkit_sfx",
        display_name="Mixkit Sound Effects",
        media_type="sfx",
        homepage="https://mixkit.co/free-sound-effects/",
        license_name="Mixkit Sound Effects Free License",
        license_url="https://mixkit.co/license/#sfxFree",
        commercial_ok=True,
        attribution_required=False,
        risk_badge="FREE_COMMERCIAL",
        summary_zh="免费可商用音效、无需署名，可直接用于短视频/YouTube/B站/商业成片；禁止转售独立音频文件。",
        captae_compatible=True,
    ),
}


def license_dict(site_id: str) -> dict:
    return asdict(LICENSES[site_id])
