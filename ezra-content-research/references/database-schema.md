# 知识库数据库结构、统一检索接口与物化目录

## 1. 库位置与 Skill 分离原则

- 数据库根（LIB）：默认 `~/Documents/Codex/视频/Ezra-Content-Library`。
- SQLite 主库：`<LIB>/database/content_library.sqlite`（交付快照约 **117,428,224 B**、**56 张表**；注意随母题、受众洞察与后续增量入库其 SHA-256 会正常演进，不要在文档里把某个 sha 写死成永久校验值）。
- 路径解析优先级：`--db` 参数 > 环境变量 `EZRA_CONTENT_DB` > `<--library-root>/database/content_library.sqlite` > 默认 LIB 路径。
- **Skill 与数据库分开存放**：本 Skill 装在 `~/.dsh/skills/ezra-content-research/` 与 `~/.codex/skills/ezra-content-research/`，不含数据库文件；读取真库时从任意 cwd（如 `/tmp`）调用 Skill 脚本即可。

## 2. 只读连接与写入铁律

```python
import sqlite3
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
conn.row_factory = sqlite3.Row
# 只执行 SELECT / PRAGMA table_info；不要 commit 任何写操作
```

- **绝不手工 SQL 写主库**：不 `INSERT/UPDATE/DELETE` 业务表，不跑 `VACUUM` 或重建 FTS 到主库。
- 调 `scripts/search.py` 检索时**不传 `--log-search`**（传了才会往 `search_logs` 表写一行）。本 Skill `scripts/query_library.py` 已封装禁传该参数并以子进程 `python -B` 调起。
- **正式增量导库**只通过 LIB `scripts/update.py` 完成：先 `python3 -B scripts/update.py --dry-run --require-clean-audit-pass`（在 `/tmp` 临时副本上演算，`database_written=False`）确认门禁全绿，再执行正式导入（注意 `update.py` 不带 `--library-root` 时须确保 cwd 在 LIB 根，否则显式传 `--library-root`）。

## 3. 核心表结构与实测行数（2026-12-24 t26 后状态）

数据库共 56 张表（含 FTS5 影子表与连接表）。核心表：

| 表名 | 当前行数 | 关键列 / 说明 |
|---|---:|---|
| `creators` | 323 | 46 列；`creator_id`(PK), `creator_name`, `platform`, `platform_code`, `platform_user_id`, `profile_url`, `followers`, `primary_category`, `research_tier`, `sample_type`, `bili_check`(JSON 文本), `other_platforms`, `indexed_work_count`, `observed_at`, `analysis_version`, `confidence` 等 |
| `accounts` | 328 | `account_id`(PK), `creator_id`, `platform`, `platform_code`, `platform_user_id`, `profile_url`, `nickname`, `followers`, `is_primary`(1 主账号 / 0 副账号), `identity_status`；323 主账号 + 5 个跨平台 evidence_linked B站副账号 |
| `works` | 1,286 | 超 70 列（含 `WORK_FIELDS_35` 与审计列）；`work_id`(PK), `creator_id`(FK), `title`, `original_url`, `publish_date`, `views`/`likes`, `quality_score`, `sub_scores`(JSON 文本), `score_coverage`, `score_provisional`(0/1 整数), `quality_grade`, `analysis_depth`, `content_status`, `content_status_flags`(JSON), `full_text_path`, `full_text`, `text_excerpt`, `transcript_method`, `text_storage_state`, `subtitle_digest_text`, `deep_analysis_md_path` 等 |
| `analysis_reports` | 72 | 12 维深拆报告表（**表名是 `analysis_reports`**）：`report_id`(PK), `work_id`, `md_path`, `dimensions_json`, `emotion_timeline_json`, `key_quotes_json`, `method_tags_json`, `summary` 等 |
| `scores` | 视导入 | `score_id`, `work_id`, `sub_scores`(JSON), `quality_score`, `score_coverage`, `score_provisional`, `quality_grade` |
| `comment_samples` | 17,922 | 清洗保留匿名评论（唯一入库评论表）：`comment_key`, `work_id`, `platform`, `layer`, `like_count`, `text`, `text_length`, `is_long_comment`(0/1), `sampling_priority`, `is_water`(0), `sampling_bias_note` |
| `comments_removed` | 300 | 清洗剔除审计表（**绝不用于受众抽样**） |
| `comments_clean`（视图） | 17,922 | 指向 `comment_samples` 的只读视图，行数同 `comment_samples` |
| `subtitle_digests` | 77 | 列名注意带 `_json` 后缀：`work_id`(PK，**本表无 `platform` 列，查平台须 JOIN `works`**), `title`, `one_line_summary`, `content_outline_json`, `key_points_json`, `key_quotes_json`, `emotional_curve_json`, `noise_removed_count`, `source_char_count`, `clean_char_count`, `digest_char_count`, `digest_md_path` |
| `themes` | 77 | 母题卡表：前 18 列即模板 18 键（`theme_id` PK, `theme_name`, `category`, …, `evidence_confidence_and_gaps`） |
| `work_themes` | 477 | `work_id`, `theme_id`（联合主键）+ `evidence` |
| `audience_insights` | 308 | `insight_id`(PK), `work_id`, `topic`, `insight_type`, `insight`, `content`, `representative_quotes_json`, `sample_size`, `method`, `is_inferred`, `bias_note`（248 深拆导入 + 60 `ai_t26_` 精选） |
| `account_links` | 41 | 跨平台账号关联证据表（36 `bili_anchor` + 5 `evidence_linked`）；`identity_links` 为 0（正常设计） |
| `bili_check` / `identity_candidates` | 核查记录 | B站同名核查与候选身份台账 |

### 关联维表与 FTS5 表

- 方法/标签维表与作品连接表成对存在：`narrative_methods`/`work_narrative_methods`、`writing_methods`/`work_writing_methods`、`visual_methods`/`work_visual_methods`、`emotions`/`work_emotions`、`characters`/`work_characters`、`relationships`/`work_relationships`、`topics`/`work_topics`、`themes`/`work_themes`；另有 `creator_categories`、`creator_topics`、`work_sources`、`work_sources`/`sources`、`publications` 等。
- FTS5 全文检索表：`works_fts`、`creators_fts`、`themes_fts`（各带 `*_content/data/idx/docsize/config` 影子表）。**直接 SQL 查询时也优先用 `search.py` 接口**，它保留同段硬约束、来源对应和检索方式。

## 4. 统一检索接口：`scripts/search.py` 与 14 个顶层键

支持 Prompt §14 要求的 13 种检索（按选题、情绪、核心观点、人物关系、女性议题、文学作品、博主、叙事结构、文案方法、视觉隐喻、受众反馈、内容质量及多条件组合）。

### 命令行参数（以当前帮助为准）

`--topic`（可多次或逗号分隔）、`--query` / 位置参数查询词、`--emotion`（逗号分隔软匹配）、`--category`、`--min-score`（显式传入时严格过滤 `quality_score IS NOT NULL AND quality_score >= 阈值`）、`--limit`（默认 20，作用于 `representative_works`）、`--format`（`json/md/markdown/csv`）、`--creator`、`--keyword`（可多次）、`--platform`（可多次，`platform_code` 或中文名）、`--relationship`（可多次）、`--literature`（可多次）、`--narrative`（可多次）、`--writing`（可多次）、`--visual`（可多次）、`--audience`（可多次）、`--db`、`--library-root`、`--log-search`（**只读调用禁止加**）、`--observed-at`。

### 输出顶层恰好 14 个键（顺序即 Prompt 标准顺序）

1. `query` 2. `matched_topics` 3. `related_creators` 4. `representative_works` 5. `core_insights` 6. `narrative_methods` 7. `writing_methods` 8. `emotional_patterns` 9. `visual_metaphors` 10. `audience_insights` 11. `contrasting_views` 12. `overused_angles` 13. `creative_opportunities` 14. `source_references`

- 不带 `--observed-at` 且不写日志时无动态时间戳。使用相同库、机器、模型和运行环境对照排名及来源片段。换设备或推理版本后重验，不跨设备保证浮点排序一致。
- 查看 `query.match_mode` 和 `query.coverage_note`。超过五个有效字符的自然问句默认使用 `bge_zh_qwen3_rerank_verify`，本机按连续字词与 BGE 段落向量召回，临时改写只用于找同义材料。Qwen3 先排序再对照原问查主体、动作及条件。候选仅限可溯源正文和字幕归纳。近似重复的段落只占一个位置。书名请加《》或用 `--literature`。书名、作者、平台和显式质量筛选不能借其他作品满足。
- `literal_same_passage_fts5` 指短词或手动条件，索引线索仍须回查。`literal_fallback` 表示来源变动、索引缺失或环境故障导致降级，先说明缺口并按项目说明恢复。不得把降级结果当成语义检索验收。语义模式的 `focus_groups` 只辅助查评论和母题。
- 仅默认模式固定 14 键。`--focus` 可重复，每组中用 | 分开近义词。作品数与评论数均不保底，允许返回空。受众摘记须关联入选作品；`is_inferred=1` 表示推断。母题的 `counter_hypothesis` 只提供反查方向，`contrasting_views` 留给有出处的对立观点。不存在对应证据就留空。
- 技能入口额外支持 `--brief` 和 `--review`，输出结构见[选题研究与交接](../references/topic-research.md)。历史题库和原始验收快照保留原样，不代表新版结果。

## 5. 文件物化与导出目录

- `01-博主档案库/`（323 个 md）、`02-作品索引库/`（1,286 个 md）、`03-重点作品深度拆解/`（72 个深拆 md）——由 t22 物化生成，只建 01–03。
- 主题研究目录（由 t25–t29 建立）：`08-情感母题库/`、`09-文案表达库/`、`10-叙事结构库/`、`11-标题与简介库/`、`12-视觉隐喻库/`、`13-字幕与音乐研究/`、`14-观众评论研究/`、`15-跨博主对比/`、`16-高质量原创案例/`、`17-反面案例/` 及 `19-研究结论/` 下的研究报告。
- `exports/`：结构化导出（CSV 带 UTF-8 BOM、JSONL 与 SQLite 同列）；`exports/themes.jsonl` 77 行非空。
- `dashboard/index.html`：单文件离线 HTML（内联数据，0 外链，可直接浏览器打开）。
- 查询时用 `scripts/query_library.py` 或直接 `python3 -B <LIB>/scripts/search.py ... --format json` 获取最新库状态（不要用旧导出的 CSV 代替实时检索结果）。
