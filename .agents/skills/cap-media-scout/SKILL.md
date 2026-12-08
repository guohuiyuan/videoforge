---
name: cap-media-scout
description: "VideoForge 原子能力 7：整合 guohuiyuan/media-scout（12 站并发搜索视频/透明PNG/动图/音效并透明标注版权许可）与 Captae MCP（视频下载入库、library_query 查重、share_video 听写与关键帧理解、search_cues/get_cues 字幕定位、trim/convert/concat 轻量预处理），打通「找素材 → 看版权 → 下本地 → 读内容 → 定切点」闭环。"
display_name: "能力 · Media Scout 多源搜素 × Captae 下载与听写"
version: 1.0.0
license: AGPL-3.0
tags: [capability, media-scout, captae, mcp, broll, bilibili, youtube, download, transcript, cues]
---

# cap-media-scout · Media Scout × Captae 素材检索与下载闭环

将开源工具 **`guohuiyuan/media-scout`**（已内置在 `tools/media_scout/`，零 `pip` 依赖）与本地 **`captae` MCP** 组装为 VideoForge 统一素材获取底座，供所有 `vf-*` 模板自由调用：
- **`media-scout` 只做搜索与版权标注**：一句关键词并发搜 12 个主流站点，输出 `captae_url` + 明确 `license` / `commercial_ok` / `risk_badge`；
- **`captae` MCP 负责下载、入库与内容理解**：无需手写反爬或 `yt-dlp` 参数，直接下载 B 站 / YouTube / 直链 / M3U8，并用 `share_video` / `subtitle` / `search_cues` 快速定位高能片段时间点。

---

## 一、Media Scout 多源检索（12 站开箱即用）

内置位置：`tools/media_scout/media_scout.py`（自动读取同级 `tools/media_scout/.env` 或 `../media-scout/.env` 中的可选 API Key / Cookie）。

| 类别 | 站点 ID | 商用许可 | 关键词语言建议 |
|---|---|---|---|
| **可商用空镜视频** | `mixkit_video`, `pexels_video`, `pixabay_video` | ✅ 免费商用（免署名） | **英文**（如 `coffee shop`, `coding`） |
| **案例/解说视频** | `bilibili`, `youtube`, `33_agilestudio` | ⚠️ 需合理引用/署名 | **中文 / 英文** |
| **透明 PNG / 动图** | `cleanpng`, `pngimg`, `soogif`, `weshine` | ❌/⚠️ 非商或需授权 | PNG 用英文、动图用中文 |
| **可商用音效** | `mixkit_sfx`, `pixabay_sfx` | ✅ 免费商用 | **英文**（`whoosh`, `pop`, `click`） |

常用命令：
```powershell
# 1. 配置体检（不暴露密钥）
python tools/media_scout/media_scout.py doctor

# 2. 搜可商用空镜 B-Roll（JSON 返回 captae_url）
python tools/media_scout/media_scout.py search "coding desk" --type video --commercial-only --limit 5 --json

# 3. 搜 B 站 / YouTube 开源项目演示或案例视频
python tools/media_scout/media_scout.py search "ShareX 截图" --site bilibili,youtube --limit 5 --json

# 4. 搜透明 PNG / 中文表情包 / 可商用音效
python tools/media_scout/media_scout.py search "brain" --site cleanpng,pngimg --limit 5 --json
python tools/media_scout/media_scout.py search "思考" --site soogif,weshine --limit 5 --json
python tools/media_scout/media_scout.py search "whoosh" --type sfx --commercial-only --limit 5 --json

# 5. 查看全部 12 站版权许可总表
python tools/media_scout/media_scout.py licenses
```

---

## 二、Captae MCP 标准调用链路（下载 → 入库 → 听写定位 → 粗剪）

拿到 `media-scout` 返回的 `captae_url`（或 `captae_download_queue.json` 中的列表）后，按以下顺序调用 `captae` MCP 工具：

1. **先查本地库避免重复下载**：`captae.library_query`（按关键词/分类检索本地已有素材）。
2. **稳定下载到本地并入库**：`captae.download`
   - 参数：`url`（页面 URL / 直链 / M3U8）、可选 `output_dir`（如 `work/<topic>/raw`）、`resolution`（如 `"1080p"` 或 `"720p"`）、`format`（`"MP4"`）、`start`/`end`（支持只下局部区间）、`wait: true`。
   - 适合批量并行下载《大肥鱼开源榜》所有上榜项目的 B 站原片。
3. **AI 直接读懂视频内容 & 精准找高能起点**：
   - `captae.share_video`（传 `path` / `asset_id` / `url`，可选 `max_frames`）：一次性返回**带时间戳的完整口播转写 + 关键帧截图 + 元数据**，直接用来挑《大肥鱼开源榜》的高能演示锚点（`clip_anchors.json`），零盲剪！
   - `captae.subtitle` → `captae.search_cues` / `captae.get_cues`：为素材生成字幕并按关键词秒查句子起止秒数（精准避开片头废话与半句截断）。
4. **轻量预处理**：
   - `captae.trim` / `captae.convert` / `captae.concat`：单条粗裁、转码或拼接；
   - `captae.library_add_tag` / `captae.library_set_category`：按期数或领域打标签归档，方便跨期复用。

---

## 三、合规与安全红线
- 严禁绕过任何站点的 CAPTCHA / 人机验证或付费权限；若站点返回 `needs_cookie` / `needs_api_key`，如实提示用户在 `.env` 填入自有凭据。
- 所有素材须遵循原站版权许可（B 站/YouTube 案例片段用于排行榜/科普时，坚持短片段合理引用并在画面与简介署名原作者与 BV 号）。
