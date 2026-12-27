# 博主档案模板（对应 CREATOR_FIELDS_31 + 审计字段）

> 使用说明：复制本模板新建档案；31 个标准字段不可改名或删除。未观测数值（如 `followers`、`public_work_count`）写 `null` 并在 `source_evidence` 注明未观测原因，禁止编数。本模板对应主库 `creators` 表与 `01-博主档案库/` Markdown。

## Frontmatter / 标准 31 字段清单

- `creator_id`：`creator_<platform_code>_<suffix>`（同平台内唯一）
- `creator_name`：公开显示昵称（字符串）
- `platform`：平台中文名（如 `B站`、`豆瓣读书`）
- `platform_user_id`：平台侧公开唯一 ID（如 B站 mid 字符串、豆瓣 uid 字符串；无平台 ID 时用规范化主页 URL）
- `profile_url`：可公开回查的主页 URL（必填，真实存在）
- `other_platforms`：已证实跨平台账号数组（默认 `[]`；昵称相同不等于同人）
- `followers`：公开粉丝数整数；未获取写 `null`
- `followers_observed_at`：粉丝数观测时间 ISO8601；未观测写 `null`
- `public_work_count`：公开作品总数；未知写 `null`
- `indexed_work_count`：本知识库已索引该作者作品数（整数）
- `coverage_rate`：索引覆盖率（0–1 小数；无法计算写 `null`）
- `first_publish_date` / `latest_publish_date`：仅指本批入库样本观察到的首末发布日（不得冒充生涯边界时须注明）
- `update_frequency`：观察到的更新频率文字描述（无依据写 `null`）
- `primary_category`：12 大类标准短名之一（如 `文学名著与深度阅读`）
- `secondary_categories`：次要类别数组（0–3 个）
- `core_topics`：核心议题标签数组
- `content_positioning`：内容定位（基于具体作品证据）
- `target_audience`：目标受众画像（标研究者判断或评论证据）
- `narrative_style` / `writing_style` / `emotional_style` / `visual_style`：叙事 / 文案 / 情感 / 视觉风格（每项给 1 个以上作品证据锚点）
- `representative_works`：代表作 `work_id` 数组（必须存在于本库 `works`）
- `strengths` / `weaknesses` / `transferable_methods`：优势 / 短板 / 可迁移方法（数组或分段列表，逐条给证据）
- `research_score`：研究优先级综合分（如有，说明算法；不要与作品 `quality_score` 混淆）
- `research_tier`：博主分级 `S` / `A` / `B` / `C`（单字符）
- `last_updated`：本档案最后更新时间 ISO8601
- `source_evidence`：来源证据数组（URL、请求/命令、观测时间、文件路径快照）

## 审计与扩展字段（数据库同名或扩展元数据）

- `platform_code`：如 `bili` / `zhihu` / `wb` / `weread` / `douban_book` / `douban_movie` / `youtube` / `reddit`（pending 为 `xhs`/`dy`）
- `scope_status`：`active`（active 8）/ `pending_low_freq`（小红书、抖音）/ `skipped`（快手、贴吧：用户指示跳过不计分）/ `out`
- `identity_status`：默认 `candidate_unverified`；仅在有硬证据链时升级，跨平台关联说明方式（主/副 `accounts` 或 `account_links`）
- `sample_type`：五类标准值 `头部高粉丝博主` / `腰部优质博主` / `小众高质量博主` / `高潜力新兴博主` / `专业学者及机构`，或无法核实时 `待定`（附 `sample_type_note` 说明原因，不凭点赞数猜粉丝档）
- `content_status`：`部分可访问` 等 8 个法定状态之一
- `observed_at` / `analysis_version`（`1.0`）/ `confidence`（0–1 小数）/ `source`

## B 站同名核查记录（`bili_check` 7 键）

- 执行命令：`bili search "<昵称>" --type user --json`（核查时间、查询词写入 `queries`）
- 结果：`match_type`（`exact_name` / `similar_name` / `none_found`）、`identity_status`（一律先 `candidate_unverified`）、`candidates`（每项仅 6 键 `mid,name,sign,fans,videos,profile_url`，`mid` 为非空字符串）、`bili_works_sample_urls`、`evidence`、`checked_at`。
