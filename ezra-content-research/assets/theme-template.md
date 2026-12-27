---
theme_id: "theme_<slug_or_id>"
theme_name: "<母题标准名称（原词表内名称）>"
category: "<所属母题分组；自定义扩展写 自定义扩展>"
core_question: "<该母题追问的核心问题>"
core_conflict: "<核心冲突>"
emotional_spectrum: <["情绪1", "情绪2"]>
typical_relationships: <["关系1", "关系2"]>
character_desire_and_fear: "<人物欲望与恐惧>"
common_narratives: "<常见叙事路径>"
representative_works: <[{"work_id": "work_xxx", "title": "...", "evidence_level": "deep_report|full_text|subtitle_digest|excerpt"}]>
representative_creators: <[{"creator_id": "creator_xxx", "creator_name": "..."}]>
literary_and_philosophical_roots: "<文学与哲学根源；研究者联想须标【研究者联想】>"
classic_quotes_or_scenes: "<经典引文/场景及真实出处；不得伪托名著原句>"
audience_resonance_points: "<观众共鸣点（基于实采匿名评论与样本量，附偏差说明）>"
overused_tropes: "<常见俗套与 AI 感套路>"
counter_intuitive_angles: "<反直觉切入角度>"
creative_opportunities: "<原创创作机会>"
evidence_confidence_and_gaps: "<证据充分度：充分样本 / 未获充分样本；写明关联作品数、创作者数与缺口>"
---

# <theme_name>

> 模板规范：frontmatter **恰好 18 个英文键**（与 `themes` 表前 18 列一致，单行 flow 值兼容 JSON 解析）；正文 **恰好 18 个 Prompt 中文原词 `###` 子节**（顺序与名称不可改）。关联 `work_themes` 行必须指向 DB 真实存在的 `work_id` 与 `theme_id`。观众引文只用匿名实采评论并写固定偏差原话「平台公开评论存在幸存者偏差、算法排序偏差、水军/玩梗偏差，不代表全体受众」。

### 母题名称
<母题标准名称与别名/近义词互标>

### 核心情感
<核心情绪及其张力>

### 人物关系
<典型人物关系结构>

### 典型矛盾
<核心矛盾的两极>

### 触发事件
<现实生活中或叙事中触发该母题的事件类型>

### 常见行为
<人物在该母题下的典型行为>

### 潜在心理动机
<心理动机解释（标研究者分析）>

### 现实生活对应
<现实处境对应>

### 文学作品案例
<真实作品名、作者、版本/出处与情节核对；标明证据来源>

### 影视作品案例
<真实影视/视频作品与库内 work_id；未看原片时标证据层级>

### 代表博主及作品
<库内 creator_id / work_id、URL、quality_score、证据层级>

### 典型叙事结构
<该母题常见起承转合或 12 维拆解结构>

### 可视化意象
<可用于抽象视觉隐喻的物件、光影、空间关系（方法原理，非连续分镜）>

### 适合的语言表达
<语言质感与句式原则；示范句标【原创方法示范，非采集原句】>

### 适合的结尾
<留白/回环/反诘等结尾方式及理由>

### 常见俗套
<要避免的套路与同质化处理>

### 反向观点
<反方立场、争议空间或反例>

### 原创表达机会
<2–4 个有差异化空间的原创切入方向，附依据>
