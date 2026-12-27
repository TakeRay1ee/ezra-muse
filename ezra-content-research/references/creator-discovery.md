# 博主发现、筛选、分级与 B 站同名核查

## 1. 适用范围与现行平台配额（最高优先）

本文件服务于模式 A 的博主长期发现与建档。**现行范围以用户 2026-12-24 08:16 指令（HC §21）及 t31 任务口径为准**：

| 分组 | 平台（`platform_code`） | 建档目标与规则 | 当前主库实测主账号数（2026-12-24） |
|---|---|---|---|
| **active 8** | B站(`bili`)、知乎(`zhihu`)、微博(`wb`)、微信读书(`weread`)、豆瓣读书(`douban_book`)、豆瓣电影(`douban_movie`)、YouTube(`youtube`)、Reddit(`reddit`) | **每个 active 平台目标 ≥30 位**；可适当减少，但必须在档案与报告中写明实际数与原因；合计目标 ≥240 位 | Reddit 42、知乎 40、微博 40、微信读书 40、B站 36、豆瓣读书 36、YouTube 35、豆瓣电影 35（**合计 304，8/8 全部 ≥35 达标**） |
| **pending_low_freq 2** | 小红书(`xhs`)、抖音(`dy`) | 待定、低频采集（每小时 ≤1 次）；可如实建少量候选档案，但**不计入 active 8 达标分子分母** | 小红书 9、抖音 10（合计 19） |
| **skipped 2** | 快手(`ks`)、贴吧(`tieba`) | **用户指示跳过，不计分**（t11/t12 已 cancel）：报告与验收单列说明，不进分子分母、不补缺 | 库内 0 行 |
| **out 5** | 微信公众号、微信视频号、即刻、小宇宙、网易云音乐 | 本轮不做（旧计划或 HC 早期 active10/active7 描述凡与此冲突一律作废） | 0 |

注意：平台口径的唯一来源是 LIB `scripts/normalize.py` 的 `PLATFORM_TABLE` / `platform_scope()`（active 8 / pending_low_freq 2 / skipped 2 / out 5）；`nl.PLATFORM_INFO`、`nl.platform_targets_from_counts()`、`nl.platform_targets(conn)` 已按此口径输出（`ks`/`tieba` 为 `group="skipped"`、`target=null`，不计分、不进分子分母），`update.py`、`validate.py` 与本 Skill 的 `db_overview.py` 均引用同一来源。`db_overview.py` 仍按主库实际行数做只读统计，不把 `platform_targets` 当分母。

## 2. 12 大分类（`primary_category` 逐字用标准短名）

1. `女性力量与女性成长`（P0）
2. `爱情与情感叙事`（P0）
3. `文学名著与深度阅读`（P0）
4. `高质量原创文案与文学写作`（P0）
5. `影视深度解说与人物分析`（P1）
6. `知识动画与视觉叙事`（P1）
7. `心理学与亲密关系`（P1）
8. `母女关系/家庭与代际命运`（P1，注意中间是 `/` 不是顿号）
9. `人物传记与真实人生`（P1）
10. `哲学人性与存在主义`（P1）
11. `社会观察与现实议题`（P2）
12. `美学艺术与情绪表达`（P2）

检索时 `--category` 支持模糊简称（如 `--category "女性成长"`），建档写库时必须落标准全称。`secondary_categories` 放 0–3 个交叉类别。

## 3. 五类样本类型与反「唯头部」原则

`sample_type` 法定值（`nl.SAMPLE_TYPES_ALL`）：
- `头部高粉丝博主`、`腰部优质博主`、`小众高质量博主`、`高潜力新兴博主`、`专业学者及机构` 五类标准值；另允许 `待定`。
- **铁律（Prompt §19 #9）**：禁止只研究爆款和头部账号。候选池必须有腰部、小众高口碑、新兴高潜与专业/学者账号。
- **粉丝档位不硬猜**：当采集接口拿不到可核验的粉丝量（如豆瓣公开书评 `rexxar` JSON 只给昵称与 uid、不给粉丝数）时，`sample_type` 写 `待定` 并在 `sample_type_note` 说明原因，**禁止用书评点赞数冒充粉丝规模去判头部/腰部**。`followers` 字段写 `null` 并附 `followers_observed_at=null`。
- `research_tier` 为博主研究优先级分级，取单字符 **`S` / `A` / `B` / `C`**；它与单篇作品的 `quality_grade`（核心研究案例/重点学习等）是两套不同字段，不可混用。

## 4. 博主发现渠道（按平台真实可用性组合）

1. **站内公开搜索与榜单**：B站 `bili search "<关键词>" --type video --json` 或 `--type user` 召回候选作者；豆瓣图书 Top250 公开榜单页（`top250_*.html` 曾正常 200）、豆瓣公开书单；YouTube 公开搜索/`yt-dlp` 元数据；知乎/微博关键词检索或 MediaCrawler（在 Profile 与窗口授权范围内，遵守 `staging/_shared/run_mc.py` 安全运行器）。
2. **跨平台锚点反查**：先在 B站做同名或同领域账号检索（风控最友好），确认主阵地后再扩展其他平台公开主页；**昵称相同绝不直接合并身份**。
3. **公开社区与讨论串**：Reddit 匿名讨论社区（subreddit 聚合或 OP 作者，注意区分社区主体与普通评论者，普通评论者不当博主）、公开博客/媒体专栏（作补充来源，`platform_code` 用稳定短码并在文档注明）。
4. **口碑与评论背书交叉**：高赞长评中反复被提及的作者/书名/译者，回到原平台验证真实账号与代表作。

## 5. 统一 ID 与去重规则

- `platform_code` 固定：`bili, zhihu, wb, weread, douban_book, douban_movie, youtube, reddit, xhs, dy, ks, tieba`（非 MC 平台 `platform` 写具体中文名，如 `B站`/`豆瓣读书`/`YouTube`；注意 HC 早期非 MC 映射表中 `bili`/`wb` 等标准短码是入库使用的 `platform_code`）。
- `creator_id`：格式 `creator_<platform_code>_<suffix>`（suffix 为合法字母数字下划线短 ID 或哈希前缀），同一平台内唯一，跨任务计算一致（参见 LIB `scripts/normalize.py` 的 `make_creator_id`）。
- `platform_user_id`：平台公开唯一标识（B站为 mid 字符串，豆瓣为 uid 字符串），`creator_hash` 与其算法对齐；主库唯一性按平台 + 平台标识/ID 去重。
- `indexed_work_count` 必须等于本库 `works` 中该 `creator_id` 的真实行数（导入器自动维护；手算核对用 `db_overview.py` 或直接 SQL `COUNT(*)`）。
- 跨平台同一作品：若确为同一内容的跨平台发布且已核验，记录 `canonical_work_group_id` 与来源证据，**禁止把搬运作品当独立原创重复计数**（`is_repost_suspected` 布尔标记存疑搬运）。

## 6. B 站同名核查（所有候选必做）

- 主命令：`bili search "<昵称>" --type user -n 5 --json`（按返回 `mid` 与昵称比对；不要用 `--type video` 做身份匹配，噪声大）。
- 频率与风控：串行、限速、失败即停；遇到 `412` 风控立即停止该端点，不重试轰炸。
- `bili_check` 结构（**严格 7 键**）：
  `checked_at`（ISO8601）、`queries`（非空数组）、`candidates`（数组）、`match_type`（`exact_name` / `similar_name` / `none_found`）、`identity_status`（未证实一律 `candidate_unverified`）、`evidence`（非空数组）、`bili_works_sample_urls`（数组）。
- 每个候选对象**严格 6 键**：`mid`（非空字符串！）、`name`、`sign`、`fans`（整数或 null）、`videos`（整数或 null）、`profile_url`（`https://space.bilibili.com/<mid>`）。
- 同名核查结果默认 `other_platforms = []`、`bili_related = null`，**不合并创作者表、不合并作品**。
- 跨平台硬证据关联（如公开简介自曝 B站号）经任务流程入库后：当关联的 B站 mid 不在 B站原生博主行中时，在 DB 中以「该跨平台 `creator_id` 下挂一条 `is_primary=0` 的 B站副 `accounts` 行 + 对应 `account_links` 行」表达（当前主库 `accounts=328` = 323 主账号 + 5 副账号；`account_links=41` = 36 `bili_anchor` + 5 `evidence_linked`；`identity_links=0` 属正常设计，不是漏写）。副账号不计 V01 主账号数，不引用其粉丝量作传播指标；弱关联（如周轶君 `low_activity_weak_link`）在 `account_links.evidence` 中注明。

## 7. 博主档案质量检查清单

- [ ] `profile_url` 可公开访问或曾有真实采集快照存档（原始 HTML/JSON 存 staging `raw_public/` 等目录）。
- [ ] 覆盖 `CREATOR_FIELDS_31` 全部 31 键（模板见 `assets/creator-template.md`）。
- [ ] `sample_type` 在 6 个允许值内，`research_tier` 为 `S/A/B/C`。
- [ ] `representative_works` 中的 `work_id` 都在 `works` 表中存在，且能代表其风格而非只挑最高播放。
- [ ] `source_evidence` 非空且含可定位的 URL 或本地快照路径；`observed_at`、`analysis_version="1.0"`、`confidence` 齐全。
- [ ] 已完成 B站同名核查且未把 `candidate_unverified` 写成已证实同一人。
