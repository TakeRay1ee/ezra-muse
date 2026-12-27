# 质量控制、真实性铁律、新口径与异常处置验收

## 1. 三条追加用户口径（立即生效，覆盖一切冲突旧计划/旧执行提示）

1. **博主档案规模口径**：每个 **active 8** 平台博主档案目标 **≥30 位**；允许适当减少，但必须在档案与最终报告中**写明该平台实际数与原因**（如平台反爬 429/403、验证墙、搜索召回质量不足或筛选后严格剔重）。
   - 当前实测达标情况（`scripts/db_overview.py` 只读可查）：active 8 = B站 36、知乎 40、微博 40、微信读书 40、豆瓣读书 36、豆瓣电影 35、YouTube 35、Reddit 42（合计 **304**，8/8 ≥35 全达标）；pending 2 小红书 9、抖音 10 不计入 active 分母；skipped 2 快手/贴吧为「**用户指示跳过，不计分**」，库内 0 行。
2. **评论采样优先长评论口径**：优先 `text_length >= 50`（`is_long_comment=true`、`P1_long`）的评论样本，同时报告 `top_like/latest/normal` 三层占比与 `long_comment_ratio`；不足时用短评补足须显式说明（脚本字段 `short_backfill_count`）。评论必须匿名（`@匿名用户`）并写固定偏差原话（见 §6）。
3. **字幕优先口径**：B站已确认可提字幕，标准命令 **`bili video <BV> -s -st --json`**；YouTube 用 **`yt-dlp` 自动字幕**（`--write-auto-subs` 配合 `--skip-download`）。字幕归纳后以 `subtitle_digests`（当前 77 部：B53+YT24）为准，原字幕文件为 ≤300B 指针存根，不冒充原字幕全文。公开正文（`transcript_method='public_web_text'`）不是字幕，不进字幕链（SPEC §5.5 + Captain 07:50 覆盖 CR §4.7 L371）。

## 2. Prompt §19 17 条强制质量要求逐条落地检查

| # | 原文铁律 | 可执行检查方法 |
|---:|---|---|
| 1 | 所有博主必须真实存在，并有可回查主页 | SQL 检查 `profile_url IS NOT NULL AND profile_url != ''`，抽查 URL 形态；`profile_url` 唯一性/主账号非重复 |
| 2 | 所有代表作品必须有真实依据 | `representative_works` / `02-作品索引库` 的 `work_id` 在 `works` 存在且 `original_url` 非空（当前 `works.original_url` NULL 数为 0） |
| 3 | 禁止虚构粉丝量、播放量、评论及作者观点 | 未观测计数字段保持 `NULL` 而非编整数；引用作者观点必须有正文/字幕逐字短引锚点 |
| 4 | 禁止把搜索结果摘要当成完整作品分析 | `analysis_depth IN ('metadata_only','summary_only')` 或 `score_provisional=1` 的作品在交付物中明确标「仅据简介/索引，未通读全文」，用 `scripts/work_evidence.py` 核查 |
| 5 | 禁止将未观看的视频标记为已观看 | 非实看作品不得标 `已完成画面分析`，flags 不含画面分析标记；字幕/文本分析注明未做画面核验 |
| 6 | 禁止将未读取的文章标记为已精读 | 公开正文 `.txt` 存在且字数充足或已读原文才标 `full_text` / `已完成深度分析`；存根/digest 与节选明确区分 |
| 7 | 禁止将推断数据标记为实测数据 | 推断一律写「研究者判断/推测」，评分附 `score_coverage` 与 `score_provisional`，情绪强度标研究者判断 |
| 8 | 禁止重复计算跨平台搬运作品 | 检查 `canonical_work_group_id`、`is_repost_suspected`；B站副账号关联不合并创作者主表重复计数 |
| 9 | 禁止只研究爆款和头部账号 | `sample_type` 五类分布检查（不能全为 `头部高粉丝博主`），无粉丝数据平台用 `待定` 不硬猜 |
| 10 | 禁止只交付空数据库、空模板和研究计划 | 当前 DB 有 323 creators / 1,286 works / 17,922 comments / 72 深拆 / 77 母题 / 77 字幕 digest；新补研究同样必须落真实数据 |
| 11 | 必须区分原始事实、作者观点、观众反馈和研究者判断 | 文案四分法显式标签（见 `references/content-analysis.md` §1） |
| 12 | 所有方法论必须能够回溯至具体案例 | 方法论每条挂 `work_id` + 短引或段落锚点，短引脚本 `assert quote in source_text` |
| 13 | 对不可访问的内容如实标注，继续推进其他可执行部分 | 用 `部分可访问` / `暂时无法访问` 状态 + 状态码/原因台账，单平台受阻不停全盘 |
| 14 | 每轮任务必须落盘，支持断点续作 | staging 落盘进度 JSON 与原始响应快照，记录请求时间，重跑读进度跳过已完成项 |
| 15 | 数据库应保留采集时间、来源、分析版本和置信度 | 每张核心表含 `observed_at, source, analysis_version, confidence`（非空计数检查） |
| 16 | 不擅自开通付费服务、不购买账号、不对外发布内容 | 只读公开渠道；禁止登录付费区、绕过会员墙、自动发帖/评论/点赞 |
| 17 | 研究成果应服务于原创创作，避免直接拼接、洗稿或机械模仿 | 原创示范标 `【原创方法示范，非采集原句】`；非引文摘要 LCS `<15` 汉字；引用只作分析论据 |

## 3. 跨平台身份与账号主副结构 QC（防误判）

- **昵称相同 ≠ 同一人**：B站同名核查全部默认 `identity_status="candidate_unverified"`，`other_platforms=[]`、`bili_related=null`。只有硬证据链才能建立关联，且在 DB 中以「跨平台 `creator_id` 下挂 `is_primary=0` 副 `accounts` + `account_links` 行」记录时，不合并 `creators` 或 `works`。
- `account_links` 当前 41 行（36 `bili_anchor` + 5 `evidence_linked`），`identity_links` 为 0 是正常设计；弱关联 `low_activity_weak_link`（如周轶君）在 `account_links.evidence` 中说明，`followers` 保持 NULL 不引用为传播数据。
- 官方 `validate.py` 的 V01 按 `is_primary=1` 主账号校验，副账号不计主账号数；验收脚本不要拿 `accounts` 全表 COUNT 与 `creators` 简单相减报错。

## 4. 清洗与入库门禁链（新数据进入主库前必过）

1. **Staging 隔离**：采集与清洗只写各自授权的 `staging/<key>/` 与 `staging/_clean/`；不写主库。
2. **清洗规范**：`staging/_clean/CLEANING_RULES.md`（冻结 sha256 `943a8360b6961c14a1fad695235059dc62c247c86d3c1fae4b11135ffe9ef916`）；评论只从 `staging/_clean/comments_clean.jsonl` 入库，字幕 digest 只覆盖 HC §20 的 77 个字幕作品。
3. **独立清洗验收**：`staging/_clean/cleanup_audit.md` 顶部 20 行含 `VERDICT: PASS` 且 A01–A22 通过（当前 t37 已通过）。
4. **存储瘦身与完整性**：字幕 `.txt`/`.json3` ≤300B 6 键 KV 存根（`source_sha256` 对 `manifest.actions[].sha256_before`）、无原字幕备份、受保护 JSONL 字节 sha256 不变、`storage_manifest.json.gate_results` 21 项全 `passed: true`、闭合 `saved_bytes == actions_saved_bytes_gross - new_artifacts_bytes`（误差 0），`files_excluded` 固定为 `storage_manifest.json` 与 `cleanup_audit.md`。非字幕原文 `grep` 探针时豁免 `works.text_excerpt`、`source_evidence`、`deep_analyses.key_quotes/deep_md` 与 `_clean` 审计证据，不把它们误报为原文残留。
5. **官方体检与 dry-run**：
   ```bash
   cd ~/Documents/Codex/视频/Ezra-Content-Library
   python3 -B scripts/validate.py --strict-clean --strict --format json   # 期望 rc=0, ok=true, errors=[], warnings=[]
   python3 -B scripts/update.py --dry-run --require-clean-audit-pass --library-root "$PWD" --db "$PWD/database/content_library.sqlite" --staging-root "$PWD/staging"   # 期望 exit 0, database_written=false
   ```
   存储闭合复算：`python3 -B` 独立 `os.walk` 计算 `staging/` apparent bytes（排除 `files_excluded` 后应等于 `manifest.totals.after_bytes`）。

## 5. 平台风控与异常处置矩阵（遇到立即照做）

| 异常信号 | 立即动作 | 禁止动作 | 记录字段建议 |
|---|---|---|---|
| `bili user-videos` 返回 `412` | 永久停用该端点，改用公开搜索/单稿 `bili video` | 循环重试 412 | `error_status=412, action_taken=stop_endpoint` |
| 豆瓣 HTML `403` / `429` / `sec.douban.com` 跳转 | 熔断 HTML 路径，改用公开匿名 `m.douban.com/rexxar/api/v2/` JSON（无 Cookie）或暂停 | 伪造 Cookie、解 `sec.douban.com` 验证 | HTTP 状态码、跳转 `final_url`、熔断时间 |
| YouTube `429 Too Many Requests` | 停拉字幕或评论，已得样本如实使用，缺失标未提取 | 代理池硬绕、连续重试 | `independent_recheck: unavailable`（核查场景） |
| Reddit `humanity` / 登录墙 | 停止直连，标 `部分可访问` 并保留公开索引片段 | 绕 humanity 验证、用未授权镜像 | `snippet_only=true, score_provisional=1` |
| 滑块验证码 / 短信验证 / 登录弹窗 | 立即停止并保留截图或响应证据到任务日志目录 | 自动打码平台或破解验证 | `content_status='暂时无法访问'` |

## 6. 偏差声明原词与交付前自检命令

固定原话（一字不差，报告/受众库/脚本输出必须原样包含）：

`平台公开评论存在幸存者偏差、算法排序偏差、水军/玩梗偏差，不代表全体受众`

跨平台/高低表现比较追加：`相关不等于因果`（并列出混杂变量：发布时间、账号规模、平台分发差异）。母题或文学根源属研究者联想时标 `【研究者联想】`。

本 Skill 一键自检组合（从任意目录运行，全部预期 `selftest: "passed"` 或 exit 0，且不改变 DB sha256）：

```bash
for s in query_library db_overview sample_comments work_evidence score_work; do
  python3 -B "<SKILL_DIR>/scripts/$s.py" --selftest || exit 1
done
```
