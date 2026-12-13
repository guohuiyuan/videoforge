---
name: cap-oss-scout
description: "VideoForge 原子能力 6：开源领域排行榜数据工坊——输入一份 GitHub 仓库列表，自动通过 guohuiyuan/media-scout 搜 B 站单项目最高播专题视频、抓 GitHub 实时数据与 commits.atom 最新提交日期、跑 GitHub × B 站双维透明公式算分、自动拆分主榜/附页、批量抓产品图标并输出 captae_download_queue.json 交给 captae MCP 下载，再用 300–3200Hz 人声谷点完成句间停顿精剪。"
display_name: "能力 · GitHub 列表一键算分 / 评论区挖掘 / 句间精剪"
version: 1.1.0
license: AGPL-3.0
tags: [capability, oss-scout, media-scout, captae, bilibili-comments, github, ranking, sentence-cut, icons]
---

# cap-oss-scout · GitHub 列表一键出榜、评论区挖掘与句间精剪

专为《大肥鱼开源榜》（`vf-oss-rank`）打造的程序化数据与素材管线（`tools/oss_scout/`），与 **`cap-media-scout`**（`guohuiyuan/media-scout` + `captae` MCP）无缝衔接。

---

## 0. 第 0 步：自动生成候选 GitHub 项目列表（种子评论区推荐 + GitHub 同类搜库）

不需要手动拍脑袋凑名单：只要给 **1 个种子 GitHub 项目 + 它的 B 站视频 BV 号 + 领域关键词**，程序自动从两条路径汇集候选仓库：
1. **B 站评论区挖掘同类推荐**：抓该 BV 的热评与子楼，提取直接贴出的仓库与高频软件名，去 GitHub 自动验证区分「**评论区开源推荐**」与「**疑似闭源标杆**（输出 `closed_candidates.json`）」；
2. **GitHub 同类高星项目 Scout**：按领域关键词 + 种子仓库 `topics` 搜索同类高星开源库，去重汇总输出一份可直接编辑审阅的 **`repos.txt`** 与 **`discovery_report.md`**。

```powershell
# 只需给 1 个 GitHub 仓库链接即可（--seed-bvid 与 --domain 均自动发现与推断）
python tools/oss_scout/discover_candidates.py `
  --seed-repo https://github.com/yuan278501381/Tools3000 `
  --out-dir work/<topic>
```
> **Agent 兜底补漏铁律（必做）**：程序产出初版 `repos.txt` 与全量 `comments.json` 后，Agent 必须通读评论区中文外号/谐音（补齐正则抓不到的项目）、剔除跨品类与纯开发库噪声、按 Windows/macOS/Linux 与老牌维度补漏，并补全 3–4 个闭源对照标杆进 `closed_candidates.json`，确认无遗漏后再交给第 1 步 `build_oss_rank_data.py`！

---

## 1. 第 1 步：吃 GitHub 项目列表 → 一键拿全套 `vf-oss-rank` 数据与双维算分

只要给一份 GitHub 仓库列表（TXT 每行一个 `owner/repo` / URL，或 `--repos`，或 JSON），程序会自动跑完：
1. 抓 GitHub 实时 `stars` / `forks` / `lang` / `license` / `description`（REST API 限流时自动降级 HTML 解析）；
2. 通过 `commits.atom` 免限流抓取每个项目的最新提交日期（`updatedAt`）；
3. 调用 **`guohuiyuan/media-scout`**（`search_bilibili`）+ B 站最高播复核，自动过滤多软件合集/盘点，锁定每个项目在 B 站的**单项目最高播专题视频**及完整互动数据 + `pubDate`；
4. 运行透明双维修正公式算出 `GitHub分`、`B站分`、`综合总分`、单维排名 `subRanks` 与实时倍率 `multipliers`；
5. 自动分流：**有 B 站专题视频 → `mainRank` 计分；无专题视频 → `appendixPages`（每页 4 款，带 GitHub 更新日期）**；
6. 可选同步挖掘 `--seed-bvid` 评论区热评（填充 OP 争议墙）+ 自动抓取全部真实产品图标；
7. 一次性输出三大文件：`ranked_data.json`（直供 Remotion）、`captae_download_queue.json`（直供 `captae.download`）、`score_report.md`（透明算分报告）。

```powershell
# 方式 A：直接传仓库清单（逗号分隔）
python tools/oss_scout/build_oss_rank_data.py `
  --repos "ShareX/ShareX,hiroi-sora/Umi-OCR,flameshot-org/flameshot,sw33tLie/macshot" `
  --domain "截图" `
  --issue "#01" `
  --subtitle "Snipaste 开源替代品专场" `
  --out-dir work/<topic> `
  --icons-dir public/icons/<topic> `
  --icons-prefix icons/<topic> `
  --clips-prefix clips/<topic>

# 方式 B：传 repos.txt 文件（每行支持 `owner/repo` 或 `owner/repo | 中文名 | 搜索别名 | 可选BV号 | 来源标签`）
python tools/oss_scout/build_oss_rank_data.py `
  --repos-file work/<topic>/repos.txt `
  --domain "开源音乐播放器" `
  --issue "#02" `
  --subtitle "桌面开源音乐播放器专场" `
  --seed-bvid BV1xxxxxxxxx `
  --closed-file work/<topic>/closed_benchmarks.json `
  --out-dir work/<topic> `
  --icons-dir public/icons/<topic> `
  --icons-prefix icons/<topic> `
  --clips-prefix clips/<topic>
```

### 双维透明算分公式（程序自动计算）
- `修正G = min(1, (30000 + Star) / (2 × Star))`
- `GitHub分 = round((Star × 10 + Fork × 25) × 修正G)`
- `修正A = min(1, (100000 + 播放) / (2 × 播放))`
- `B站分 = round(播放 × 修正A + 赞×10 + 币×20 + 藏×20 + 评×30 + 享×20 + 弹×10)`
- `综合总分 = GitHub分 + B站分`

---

## 2. 配套单步工具（可独立按需调用）

- **B 站种子评论区挖掘**：`python tools/oss_scout/bilibili_comments.py <BV> --pages 4 --out work/<topic>/comments.json`
- **GitHub 领域关键词搜库 / 离线重算**：`python tools/oss_scout/scout_rank.py discover --query "..."` / `score --input ... --out ...`
- **真实产品图标批量补抓**：`python tools/oss_scout/fetch_icons.py --data work/<topic>/ranked_data.json --out-dir public/icons/<topic> --rel-prefix icons/<topic>`
- **对接 `captae` MCP 下载 & 看片定锚点**：
  - 读取 `work/<topic>/captae_download_queue.json`，用 `captae.download` 批量拉取 `captae_url`；
  - 用 `captae.share_video` 或 `captae.subtitle` + `captae.get_cues` 读取带时间戳的转写与关键帧，确定每条视频高能演示起止秒数（写入 `clip_anchors.json`）。
- **周榜节奏 + `300–3200Hz` 人声谷点句间停顿精剪**：
```powershell
python tools/oss_scout/sentence_cut.py `
  --data work/<topic>/ranked_data.json `
  --raw-map work/<topic>/raw_mapping.json `
  --out-dir public/clips/<topic> `
  --rel-prefix clips/<topic> `
  --anchors work/<topic>/clip_anchors.json
```
自动完成周榜阶梯时长对齐（尾段 ~22s / 中段 ~25.5s / TOP 3 ~30s）、`300–3200Hz` 人声谷点停顿吸附（绝不半句截断）、竖屏模糊补边 16:9、`-16 LUFS` 统一与平滑淡入淡出，并回写精确 `clipSec`。

已有人工复核的切点时，追加 `--reviewed-bounds work/<topic>/reviewed_bounds.json`。例如 `{"7": [12.36, 37.0]}` 指定第 7 名的起止秒数。该项直接校验边界并对齐到 30 fps，跳过自动找停顿。其余名次仍按原流程处理。重新剪辑会覆盖同名片段，已做遮挡的素材请使用独立输出目录。
