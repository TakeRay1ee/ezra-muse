# 公开作品记录模板（对应 WORK_FIELDS_35 + 审计与评分字段）

> 使用说明：每条公开作品一行 JSONL（staging）或一张档案卡。35 个标准字段不可缺名；`work_id` 与 `original_url` 唯一可回查；未观测的播放/点赞/收藏/评论/分享数写 `null`，不得写 0 冒充实测。

## WORK_FIELDS_35（标准 35 字段）

1. `work_id`：如 `work_<platform_code>_<native_id或url哈希>`（平台内唯一）
2. `creator_id`：必须对应 `creators.creator_id`（无外键孤儿）
3. `platform`：平台中文名（如 `B站`）
4. `original_url`：原始作品 URL（真实可回查；标准化去跟踪参数与尾斜杠）
5. `publish_date`：发布日期（未知写 `null`）
6. `observed_at`：本次观测时间 ISO8601（带时区）
7. `title`：原始标题（逐字；不得润色后冒充原标题）
8. `description_summary`：简介/摘要（标明是作者原始简介还是模型摘要；模型摘要不得冒充原文）
9. `hashtags`：话题标签数组
10. `duration`：时长秒数（视频/播客适用；未知写 `null`）
11. `views` / 12. `likes` / 13. `favorites` / 14. `comments_count` / 15. `shares`：公开计数整数或 `null`（附观测时点）
16. `content_category`：内容细分类型
17. `primary_topic`：主选题一句话
18. `secondary_topics`：次要选题数组
19. `emotional_tags`：情绪标签数组（如 `遗憾`、`治愈`）
20. `character_tags`：人物/角色标签数组
21. `relationship_tags`：人物关系标签数组（如 `母女`、`恋人`）
22. `narrative_structure`：叙事结构（简述或有原文锚点的概括；仅索引时标未验证）
23. `opening_method`：开场手法（基于实际开头文本/字幕）
24. `core_argument`：核心观点（作者观点明确归属作者）
25. `turning_point`：转折设计
26. `ending_method`：结尾方式
27. `visual_metaphors`：视觉隐喻/意象数组（未看画面不得写镜头实测，只写文本意象或引用他人已核实描述）
28. `subtitle_features`：字幕特征（无字幕/未看写 `null` 或如实说明）
29. `music_features`：音乐/声音特征（未听音写 `null`，不得凭标题猜 BGM）
30. `audience_feedback`：观众反馈摘要（必须来自实采匿名评论，附样本量与偏差）
31. `originality_analysis`：原创性分析（研究者判断）
32. `transferable_methods`：可迁移方法数组
33. `quality_score`：9 维加权质量分（1–10，或 `null`）
34. `analysis_depth`：`metadata_only` / `summary_only` / `full_text` / `subtitle` / `deep_12dim`
35. `source_evidence`：来源证据数组（含 URL、工具、请求时间、原始快照路径）

## 审计与正文/字幕/评分扩展字段

- `platform_code`、`platform_work_id`、`canonical_url`、`content_status`（8 枚举之一）、`content_status_flags`（数组，字幕类含 `已获取字幕`）
- `full_text_path`（指向本地文本，首行含 `source` / `transcript_method` / `tool`）、`text_excerpt`（200–500 字连续节选）、`transcript_method`（如 `platform_subtitle` / `platform_auto_subtitle` / `public_web_text`）
- `text_storage_state`（如 `cleaned_public_text` 或字幕清洗态）与 `subtitle_digest_path`：注意 t36 清洗后 77 个字幕作品原 `.txt` 已变为 ≤300B KV 存根，`subtitle_digests` 是字幕内容入口
- `sub_scores`（9 键字典）、`sub_score_notes`（逐维证据说明）、`score_coverage`、`score_provisional`（布尔或 0/1 按接口约定，入库 DB 为 0/1）、`quality_grade`
- `scope_status`（`active` / `pending_low_freq` / `skipped` / `out`）、`bili_related`（默认 `null`，未证实跨平台身份不填）、`is_repost_suspected`（bool）、`analysis_version`（`1.0`）、`confidence`（0–1）
