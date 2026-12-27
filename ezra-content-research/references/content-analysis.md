# 公开作品建档、证据分级与内容分析标准

## 1. 四种信息层次（写任何结论前先标明属于哪一类）

1. **原始事实**：标题原值、作者昵称、公开 URL、发布时间、公开计数、字幕/正文中的可核对原句（引用加引号或 `「」`）。
2. **作者观点**：作者在其作品中的主张、价值判断（用「作者认为…」归属，不写成客观真理）。
3. **观众反馈**：来自匿名化实采评论的共鸣、困惑、争议与反感（必须标 `@匿名用户` 语境、样本量与偏差）。
4. **研究者判断**：我们对结构、手法、视觉转化与情绪的推断（显式写「研究者判断」或「研究者推测」）。

模型自己写的归纳示范句必须标注 **`【原创方法示范，非采集原句】`**，且与真实引文无 ≥15–20 字连续重合（禁止洗稿拼接，Prompt §19 #17）。

## 2. 8 个法定 `content_status`（逐字使用，不得自造）

`['已发现', '已建立索引', '已获取正文', '已获取字幕', '已完成画面分析', '已完成深度分析', '部分可访问', '暂时无法访问']`

- `已发现`：仅找到线索，未建档详情（当前库 10 条为回填的 Reddit 评论源帖等记录）。
- `已建立索引`：有标题/URL 等索引，正文或字幕未获取全文（如豆瓣影评列表条目、未拉字幕的 YouTube 条目）。
- `已获取正文`：已拿到公开文字正文全文（如 806 篇公开正文）或完整影评/书评。
- `已获取字幕`：已拿到真实字幕文本（当前主库未进深拆的纯字幕作品为 45 条）。
- `已完成画面分析`：必须真的逐镜头/逐画面观看核验过才能标！**文本模型未看片时严禁标此状态**，`content_status_flags` 也不得虚加。
- `已完成深度分析`：已做完整 12 维深拆且落真实报告（当前主库 72 篇 `deep_12dim`）。**注意：公开正文深拆也可以是 `已完成深度分析`，但它不代表有字幕**（须同时看 `transcript_method` 和 `content_status_flags` 是否有 `已获取字幕`）。
- `部分可访问`：公开片段/节选或部分接口字段可读，无法完整获取（如 Reddit 40 篇公开索引片段、豆瓣部分受限页）。
- `暂时无法访问`：因平台风控/验证/地域限制无法访问，且已如实记录时间、状态码与原因。

`analysis_depth` 实测五值与含义对应：
- `metadata_only`（179 条）：仅元数据/标题；
- `summary_only`（184 条）：摘要或简介片段，**未读全文**；
- `full_text`（806 条）：公开正文全文已读；
- `subtitle`（45 条）：基于字幕文本；
- `deep_12dim`（72 条）：12 维深度报告已完成。

## 3. 35 个标准作品字段（`WORK_FIELDS_35`）与扩展字段

完整逐字段模板见 `assets/work-template.md`。要点补充：
- `title` 必须逐字抄原标题（含原标题的标点、书名号、英文大小写），不要润色后冒充原标题。
- `description_summary` 若写模型总结，字段内或说明中须标明是摘要而非作者原始简介；库内 `11-标题与简介库` 已实证部分平台 `description_summary` 含模型元注记，不能当作者原始简介统计。
- 互动计数 `views/likes/favorites/comments_count/shares` 是**观测时点值**（带 `observed_at`），跨平台比较须注意平台规模、发布时间长短差异（高播≠高质）。
- `full_text_path`：staging 下相对 LIB 的路径或绝对路径；对应 `.txt` 首行建议带元信息头（`source` / `transcript_method: public_web_text` / `tool`），正文从第二行开始。`text_excerpt` 必须是正文 **200–500 字连续子串**（不能跨段拼接伪造连续原文）。
- `content_status_flags`：字符串数组，如 `['已发现', '已建立索引', '已获取字幕', '已完成深度分析']`；字幕作品有 `已获取字幕`，公开正文绝不加 `已获取字幕`。

## 4. 清洗后的字幕存根与公开正文保护（防误判断链或丢正文）

知识库经过 t34–t37 数据清洗与验收（`staging/_clean/`）：
- **77 个字幕作品的原 `.txt`**（B站 53 + YouTube 24）：原完整字幕已不保留在 `texts/` 下，原位覆写为 **259–269B 的 6 键 KV 文本存根**（键：`work_id, digest, source_char_count, clean_char_count, source_sha256, status`，`status=subtitle_removed_after_digest`）。`works.full_text_path` 仍指向该路径，**指向存根是合法状态，不是文件丢失或断链**；研究字幕内容应读取 `subtitle_digests` 表 / `staging/_clean/subtitle_digests/<work_id>.md` / 数据库 `works.subtitle_digest_text` 与 `key_quotes_json`。
- 30 个 YouTube `.json3` sidecar 也已原位存根化；元数据完整 info `.json` 压成 `.json.gz`（`.slim.json` 的 `raw_path` 已改指 `.gz`）。
- **886 篇 `public_web_text` / `cleaned_public_text` 公开正文与 `weread/texts` 102 文件受正文保护，零存根化、零删除**（实测验证过）。

使用本 Skill 的 `scripts/work_evidence.py --work-id <id>` 可自动判别某作品属于「深拆+原文/字幕源」「字幕存根+digest」「公开正文全文」「节选」还是「仅索引/简介」，并输出允许的分析范围与禁止声称清单。

## 5. 结构化标签与主题字段写法

- `primary_topic`：一句话核心议题（不是标签堆砌）。
- `emotional_tags` / `character_tags` / `relationship_tags`：短字符串数组，基于作品真实内容或叙事关系；跨作品关联在 DB 内通过 `work_emotions`、`work_relationships`、`work_narrative_methods`、`work_writing_methods`、`work_visual_methods` 等 junction 表索引（由 `search.py` 检索使用）。
- `narrative_structure` / `opening_method` / `core_argument` / `turning_point` / `ending_method`：五段结构分析。当只有标题/简介时填 `null` 或明确注明「仅据标题简介推测，正片未验证」，不得写成已证实的正片结构事实。
- `visual_metaphors`：区分「文本/文案中的意象」与「画面中的镜头视觉」；后者须有画面实看或公开字幕/分镜证据。

## 6. 断点续作与每轮落盘（Prompt §19 #14）

- 所有中间采集缓存、进度状态（已完成的 `creator_id`/`work_id` 集合、请求时间戳、失败状态码）落盘到本任务自己的 `staging/<key>/` 下（临时探索脚本放 `/tmp`，不把 `.tmp` 残留在 `staging/`）。
- 重跑时先读取已有进度与原始缓存，**只补缺不重抓已完成且哈希校验一致的作品**；原始详情请求记录真实耗时（不把 `duration_sec` 写成常数占位）。
- 替换质量不达标槽位时，保留替换前后清单与替换理由（如 B站同名核查弱或正文过短），并在日志说明真实请求次数。
