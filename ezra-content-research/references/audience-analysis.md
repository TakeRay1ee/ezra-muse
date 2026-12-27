# 评论区研究、长评论优先与受众洞察

## 1. 新口径：评论采样优先长评论（用户追加第 ② 条，立即生效）

- **长评论定义**：`text_length` 为去空白后的 NFC 归一化字符数（`nl.char_len`），`is_long_comment` 为布尔值且恒等于 `text_length >= 50`。
- **三档采样优先级 `sampling_priority`**：
  - `P1_long`：`text_length >= 50`（最优先，优先进入精读、母题共鸣与六库证据池）；
  - `P2_medium`：`20 <= text_length <= 49`；
  - `P3_short`：`text_length < 20`（保留少量作为短梗/氛围参照，不占主导）。
- **三层时间/热度来源 `layer`**：`top_like`（热序高赞）、`latest`（最新时间序非置顶）、`normal`（普通层）。做精选研究时主动校准 `latest` 占比，避免只读热评造成意见回音室；但某平台公开渠道确实无最新排序（如本批 Reddit `latest=0`）时如实记 0，绝不伪造。
- 当前主库基线：`comment_samples` **17,922 行**（全部 `is_water=false` 且来自 `staging/_clean/comments_clean.jsonl`），其中长评论 **7,315 条**，`long_comment_ratio = 0.4082`（40.82%）；`top_like` 5,283、`latest` 3,886、`normal` 8,753。匿名标识 `author_hash10` 在当前保留表中全部为 NULL（不存个人哈希），输出给观众/下游模型时只给 `comment_key`、`work_id`、平台、匿名文本与统计字段。

## 2. 两阶段去水军与账目（不双计、可追溯）

- **Stage 1（各采集任务内去水军）**：各平台原始抓评论后先做基础去水军，产出 `staging/<key>/water_comments_removed.jsonl`（仅台账，不入主库 `comment_samples`）和本阶段保留池 `staging/<key>/comments.jsonl`。
- **Stage 2（t34 全平台统一去噪清洗）**：以 8 份 active 平台 `comments.jsonl`（B站、知乎、微博、微信读书、豆瓣读书、豆瓣电影、YouTube 独立目录 `youtube_comments`、Reddit 独立目录 `reddit_comments`）为输入，原始共 **18,222** 条（唯一 `comment_key` 18,222）：
  - 保留 `staging/_clean/comments_clean.jsonl` **17,922** 条（严格 11+3 键，`is_water=False`、`water_reason=None`）；
  - 剔除 `staging/_clean/comments_removed.jsonl` **300** 条（审计表 `comments_removed` 同步 300 行，仅审计用，不进 `comment_samples`）；
  - 两池 `comment_key` 交集 **0**，`before == kept + removed`（18,222 = 17,922 + 300）。
- **四指标恒等式（SPEC §5.5 不双计口径）**：全局并集 `raw_deduped_count` **21,246** = Stage 1 净水军剔除 **3,024**（台账唯一键 3,067 减去与源池重叠的 43 个键）+ Stage 2 剔除 **300** + 最终保留 **17,922**。Stage 1 台账原始 3,332 行含内部重复，直接拿 3,332 相加会双计，禁止使用。
- **长评论硬保护**：`text_length >= 50` 的评论只允许命中 `ad_spam / lottery_follow / template_repeat / duplicate / irrelevant` 五类硬白名单理由删除，且必须逐条列证据。本批被删长评论 3 条（1 条 146 字招群学习搭子广告、2 条同帖 `duplicate` 副本且最高赞正本在保留集），真实文字长评论误杀 **0**。`duplicate` 剔除必须同作品下保留有同文正本。
- `removed_reason` 官方 12 枚举（按优先级首命中唯一）：`ad_spam, lottery_follow, duplicate, template_repeat, pure_emoji, pure_punct, laughter_only, agreement_only, checkin_only, irrelevant, no_content_short, other_water`。匹配采用 NFKC 归一化 + token 整串 DP 平铺（不用裸子串防「好不容易」误杀）。

## 3. 匿名化与隐私纪律

- 正文里所有 `@某昵称` 统一替换为 **`@匿名用户`**；不保存评论者昵称、UID、mid、IP 属地、头像链接等 12 类身份键；输出 Markdown 与 JSON 前跑手机号/微信号/QQ/邮箱正则与隐私检测（当前保留集实测全部 0 命中）。微信读书曾有漏脱敏微信号被清洗阶段整体掩码或按广告剔除，复用评论时要保持脱敏状态，不得还原 handle。
- `comment_key` 稳定指纹：`sha256(text + "|" + work_id)[:16]`（部分上游用 `ck_` 前缀键也原样沿用，不在清洗时随意重造改变引用）。

## 4. 六库与 `audience_insights` 表

库内 `14-观众评论研究/` 六个逐字命名子库（各 10 个子题）：
`情绪共鸣库.md`、`观众真实困惑库.md`、`高频问题库.md`、`争议观点库.md`、`未满足内容需求库.md`、`观众反感点库.md`（另含 `索引与口径说明.md` 与 60 行 `audience_insights.jsonl`）。

每个子库硬项：匿名短引（`@匿名用户`）+ 对应 `work_id` 与 URL + 样本量 `sample_size` + 固定偏差原词 + `top_like/latest/normal` 三层占比 + `long_comment_ratio` + 去重率 + 匿名化率（100%）+ Stage 1/Stage 2 基准剔除数。争议观点库双方样本集合零交集，不硬凑 50:50。

DB `audience_insights` 表当前共 **308 行**：
- **248 行**：来自深拆报告 `method_tags.audience_insights` 导入的模型深拆洞察（`method` 标模型深拆）；
- **60 行**：`t26` 精选人工核准评论洞察（`insight_id` 以 **`ai_t26_`** 为前缀，`is_inferred` 全 0，代表清洗后匿名评论精选引文）。
`search.py` 检索 `audience_insights` 优先走表（表非空时不回退 JSONL 文件），只保留能对应本次候选作品的结果。旧批次的返回量不作为下限，推断条目与真实评论分开判断。

## 5. 偏差声明（固定原话，一字不差）

`平台公开评论存在幸存者偏差、算法排序偏差、水军/玩梗偏差，不代表全体受众`

并补充：长评论优先策略会进一步降低短评与沉默读者意见的代表性；只抓热序首屏存在算法曝光偏差。任何受众结论都写成「在这批 N 条公开保留评论样本中观察到…」，不写成「中国观众都认为…」。

## 6. 抽样工具用法

```bash
# 默认长评论优先抽 20 条（不足时短评补位并计入 short_backfill_count）
python3 -B scripts/sample_comments.py --limit 20 --seed 20261224

# 按作品或平台抽样（长评阈值默认 50，可下调但会如实报告）
python3 -B scripts/sample_comments.py --platform weread --min-text-length 50 --limit 15
```
