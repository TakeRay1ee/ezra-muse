# 情感母题、情绪洞察与情绪曲线研究

## 1. 母题库现状与命名体系（`08-情感母题库/` 与 DB `themes`）

- 当前库内母题主卡 **77 张**（DB `themes` 表 **77 行**，`work_themes` 关联 **477 行**，FTS 表 `themes_fts` 77 行）：
  - 覆盖 Prompt 原词表 40 个与 HC 扩展 37 个共 77 个原词名称（3 对同大类近义词按 SPEC §8.1 合并主卡并在 `aliases` 互标，零漏词）；
  - 另有 **3 张 `category="自定义扩展"` 原创研究扩展卡**：`苦难的审美化与伦理`、`不和解也能自我保护`、`文学文本作为自我理解的中介`（这类扩展卡 `category` 标 `自定义扩展`，不冒充原词表内词）。
- `exports/themes.jsonl` 已为 77 行非空文件（638,938 B），与 `08-情感母题库/themes.jsonl` 对应。
- 主表关联：`work_themes(work_id, theme_id, method, evidence, ...)`，`work_id` 必须真实存在于 `works`，`theme_id` 存在于 `themes`。

## 2. 母题卡格式硬规范（18 个英文 frontmatter 键 + 18 个中文 `###` 子节）

使用模板：`assets/theme-template.md`。frontmatter **恰好 18 个英文键**（单行 `key: <JSON flow 值>`，无需 PyYAML 即可按行 `json.loads`）：

1. `theme_id` 2. `theme_name` 3. `category` 4. `core_question` 5. `core_conflict` 6. `emotional_spectrum` 7. `typical_relationships` 8. `character_desire_and_fear` 9. `common_narratives` 10. `representative_works` 11. `representative_creators` 12. `literary_and_philosophical_roots` 13. `classic_quotes_or_scenes` 14. `audience_resonance_points` 15. `overused_tropes` 16. `counter_intuitive_angles` 17. `creative_opportunities` 18. `evidence_confidence_and_gaps`

正文 **18 个 Prompt 中文原词 `###` 子节**（逐字顺序不可改）：
`母题名称`、`核心情感`、`人物关系`、`典型矛盾`、`触发事件`、`常见行为`、`潜在心理动机`、`现实生活对应`、`文学作品案例`、`影视作品案例`、`代表博主及作品`、`典型叙事结构`、`可视化意象`、`适合的语言表达`、`适合的结尾`、`常见俗套`、`反向观点`、`原创表达机会`。
（正文后还可附人物小传、3 种结局走向与关联卡片链接作为补充，但上述 18 个 `###` 必须齐全。）

## 3. 证据诚实分级（严禁为凑母题编案例）

- 每张卡必须标 `充分样本`（通常 ≥3 部实质作品且 ≥2 位不同创作者）或 **`未获充分样本`**（当前 77 张中 67 张充分样本、10 张如实标未获充分样本）。未获充分样本的卡写清实际作品数、缺口原因与补采方向，**绝不拿无关作品硬凑**。
- 邻近但非直接命中的证据要显式写「邻近弱证据」，直接共现计数仍如实记真实数字（如 0 就写 0）。
- `representative_works` 中每条必须带证据层级（`deep_report` / `full_text` / `subtitle_digest` / `excerpt` 或中文对应说明），标明是深拆、全文、字幕 digest 还是简介节选，不让读者误以为全部来自通读原著。
- `literary_and_philosophical_roots`：只有文献可核对的才写实出处；属于分析者自己的哲学联想时标 **【研究者联想】**。
- `classic_quotes_or_scenes`：严禁把网络流行鸡汤句伪托为名著原文；核对不到原文的标「转述/未核原句」或不用。
- `audience_resonance_points`：观众引文只用 `comment_samples` 实抽匿名评论（去空白逐字核验为评论子串），隐私正则 0 命中，附来源类型、样本量、固定偏差原话及长评偏差说明。

## 4. 情绪曲线与情感洞察（深拆第 3、9 维）

- **情感洞察（第 3 维）**：回答「这段内容替谁说出了什么说不出口的矛盾」——写具体的情感张力（例如「既渴望被无条件接住，又害怕成为别人的负担」），不要只写「感人」「共鸣强」。
- **情绪曲线（`emotional_curve` / `emotion_timeline`）**：3–6 段，每项含 `time_range`、`emotion`（简短标签）、`intensity`（1–10 **整数**）、`basis`（写明依据并标「研究者判断」）。
  - YouTube 有源时间码：用真实 `mm:ss` 或 `hh:mm:ss` 区间；
  - B站无源时间码：用 `无源时间轴（第k/n段）`，不伪造 mm:ss（这是已获批准的合规分支）；
  - 情绪强度是**研究者基于文本语气的判断**，不是实测生理指标或观众情绪测量，必须写明。
- 库内研究实例（`情绪递进与观众共鸣研究.md` 实测）：对 77 条字幕 digest 情绪曲线统计，首峰值落在前半段的作品多于后半段、唯一末段峰值极少；这类分布描述可以作为结构参考趋势，但**不能写成爆款因果公式**（相关≠因果）。

## 5. 检索母题与情绪的实操命令

```bash
# 按情绪检索作品与相关母题（14 键 JSON）
python3 -B scripts/query_library.py --emotion "遗憾,不甘" --min-score 7 --limit 20

# 按选题检索母题与情感洞察（matched_topics 返回 themes 匹配）
python3 -B scripts/query_library.py --topic "母亲为什么会把自己的遗憾留给女儿？" --limit 20

# 直接在 DB 查某母题关联的作品证据（只读 mode=ro）
python3 -B -c '
import sqlite3
import os
from pathlib import Path
root = Path(os.environ.get("EZRA_CONTENT_LIBRARY_ROOT", "~/Documents/Codex/视频/Ezra-Content-Library")).expanduser()
db = Path(os.environ.get("EZRA_CONTENT_DB", root/"database/content_library.sqlite")).expanduser()
c = sqlite3.connect(db.resolve().as_uri()+"?mode=ro", uri=True)
for r in c.execute("SELECT t.theme_name, w.title, wt.evidence FROM work_themes wt JOIN themes t ON t.theme_id=wt.theme_id JOIN works w ON w.work_id=wt.work_id WHERE t.theme_name LIKE ? LIMIT 20", ("%遗憾%",)):
    print(r)
'
```
