# 内容质量 9 维评分体系（与 normalize.compute_scores 同源一致）

> 适用：对重点作品打分。博主本身另有 `research_tier`（`S/A/B/C`），不要把博主播放量档位直接当成单篇 `quality_score`。

## 1. 三条追加用户口径在评分中的体现（立即生效）

1. **博主规模口径**：active 8 平台每平台博主档案目标 ≥30 位（可适当减少但须写明实际数与原因）——这是研究覆盖要求；**不得因为某平台博主数少于 30 就扣其作品的 `thought_literary_depth` 等质量分**（平台样本覆盖与作品内容质量分开评价）。
2. **评论长评论优先口径**：`audience_resonance`（观众共鸣，权重 10%）打分优先参考长评论（`is_long_comment=1` / `text_length>=50`）中的具体共鸣陈述与真实经历反馈，不只看短点赞或纯玩梗数；无评论数据的作品 `audience_resonance` 写 `null`（缺失标空不凭空补分），并降低 `score_coverage`。
3. **字幕优先口径**：B站字幕用 `bili video <BV> -s -st --json` 获取、YouTube 用 `yt-dlp` 自动字幕；获得字幕/正文全文的作品具备全文态评分条件（`score_provisional` 可为 0），但基于字幕（尤其 ASR 自动字幕）打 `chinese_copy_quality` 与 `narrative_structure` 时须在证据说明里注明「字幕为语音转写，可能含同音字/标点缺失，句式评价已考虑口语转写因素」。字幕归纳后引用文本来自 `subtitle_digests` 与逐字 `key_quotes`，不要把存根当原文。

## 2. 9 个维度精确英文键与权重

| 维度英文键（`sub_scores` 键名） | 中文含义 | 权重 |
|---|---|---:|
| `thought_literary_depth` | 思想与文学深度 | 15 |
| `emotional_insight` | 情感洞察能力 | 15 |
| `chinese_copy_quality` | 中文文案质量 | 15 |
| `narrative_structure` | 叙事结构 | 15 |
| `original_viewpoint` | 原创观点 | 10 |
| `audience_resonance` | 观众共鸣 | 10 |
| `visual_adaptability` | 视觉转化潜力 | 10 |
| `spread_performance` | 传播表现 | 5 |
| `transferability` | 可迁移性 | 5 |
| **合计** | | **100** |

- 每个非空维度分值为 **1–10 的数**（可带 1 位小数；超出 1–10 或非数值直接报错）。
- **必须给证据**：正式建档时配 `sub_score_notes`（9 键或已评维度字典），逐维写引文/段落位置/评论证据或传播指标观测值。缺失指标写 `null`（或 `""` 在输入时视同缺失），绝不填 5 分凑数。

## 3. 精确计算公式（已用 200 个随机向量与 LIB `normalize.compute_scores` 对测 0 差异）

- `present_w` = 非空维度权重之和；`score_coverage = round(present_w / 100.0, 4)`。
- `quality_score`：当 `present_w > 0` 时，为**按已评维度权重归一化的加权平均** `round(Σ(w_k * v_k) / present_w, 2)`（注意：**不是** `Σ(w_k*v_k)/100`，缺失权重通过除以 `present_w` 归一，再用 `score_provisional` 与覆盖率标记不确定性！）；`present_w == 0` 时 `quality_score = None`、`quality_grade = None`。
- `score_provisional`（暂定分标记，DB 中存整数 0/1）满足以下任一条件即 **1（暂定）**，否则 **0（正式）**：
  1. `quality_score is None`；或
  2. `score_coverage < 0.60`（有效权重不足 60%）；或
  3. `content_status` 不在全文态集合 **`('已获取正文', '已获取字幕', '已完成深度分析')`** 内（例如 `已建立索引`、`部分可访问`、`已发现` 的作品，哪怕给了分也是暂定分）。

## 4. 质量分档（半开区间 + 中英文档名对照）

`quality_grade` 在 DB 与 `normalize.quality_grade_for` 中使用以下 **canonical 字符串**（左闭右开）：

| 分数区间（含下界不含上界） | DB canonical `quality_grade` | Prompt §12 中文全称表述 |
|---|---|---|
| `s >= 9.0`（9.0–10.0） | `核心研究案例` | 核心研究案例 |
| `8.0 <= s < 9.0` | `重点学习` | 重点学习案例 |
| `7.0 <= s < 8.0` | `局部借鉴` | 局部具有借鉴价值 |
| `6.0 <= s < 7.0` | `普通对照` | 普通对照样本 |
| `s < 6.0` | `仅反面研究保留` | 仅在具有反面研究价值时保留 |

**边界提醒**：`8.99` 属于 `重点学习`（不是核心）；只有精确 `>= 9.0` 才进 `核心研究案例`。Prompt §12 同时允许「对于质量突出但传播表现一般的作品，允许单独纳入核心研究案例」作为研究者定性推荐，此时若修改 `quality_score` 数值仍须满足 9.0 分档规则，或单独设推荐标签而不伪造分数。

## 5. 工具用法

```bash
# 自检（含与 LIB normalize.compute_scores 的 200 随机向量对测）
python3 -B scripts/score_work.py --selftest

# 实算一条（缺失维度用 null）
python3 -B scripts/score_work.py --input-json '{"sub_scores":{"thought_literary_depth":8.5,"emotional_insight":9,"chinese_copy_quality":8,"narrative_structure":8,"original_viewpoint":7.5,"audience_resonance":null,"visual_adaptability":8,"spread_performance":6,"transferability":8},"content_status":"已获取字幕","sub_score_notes":{"thought_literary_depth":"字幕 02:10–03:40 关于记忆建构的论述"}}'
```
