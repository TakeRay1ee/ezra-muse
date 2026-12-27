# 各平台研究方法、字幕/评论提取工具与合规边界

## 1. 通用合规红线（先于任何采集技巧）

- 不得使用个人浏览器配置、保留空间或任何未授权窗口。常规库查询完全离线只读。
- **反爬/安全验证硬熔断**：遇到 HTTP `401/403/418/429`、跳转 `sec.douban.com` 安全验证页、`accounts.douban.com` 登录页、`captcha` 或 Reddit `humanity` 验证页，**立即停止该路径请求**（保存已得响应证据与错误台账），不改用伪造 Cookie、不破解验证码、不硬刷重试。可切换到**合法公开且无需绕验证的替代接口**（见下文豆瓣公开 JSON 实例）或把作品标为 `部分可访问` / `暂时无法访问`。
- **公开可回查**：所有博主、作品、评论统计必须有公开 URL 或本地留存的公开原始响应快照（落 `staging/<key>/raw_public/` 或采集原始目录），保存 `observed_at` 时间戳。
- **B站已知风控端点**：`bili user-videos` 近期多次返回 `412`，且成功时 `duration=0`/`owner.id` 空——**停用该端点，不重试**。B站按 UP 主查作品优先用公开搜索或已落盘索引；B站单稿详情与字幕用 `bili video <BV>`。

## 2. 字幕优先口径（用户追加第 ③ 条，覆盖冲突旧表述）

目标：能拿到真实公开字幕的视频**优先获取字幕**，归纳整理后保留 `subtitle_digests` 与逐字短引，不长期保留原字幕全文。

- **B站字幕主命令（已实测可提）**：
  ```bash
  bili video <BV号> -s -st --json
  # 返回 JSON 中 data.subtitle.available、data.subtitle.format（如 timeline）、data.subtitle.items[{from,to,content}]、data.subtitle.text（按行拼接文本）
  ```
  核验要点：确认 `owner.id` 与视频归属、字幕轨存在且行数 >0；B站 ASR 自动字幕常无标点和同音错字，分析时标 `platform_auto_subtitle` 并警惕专名误识。若源 `.txt` 无 `[mm:ss]` 行首时间码，归纳短引写 `timecode=null, timecode_basis="none"`、情绪区间写 `无源时间轴（第k/n段）`，**不得编造时间码**。
- **YouTube 字幕命令（`yt-dlp`）**：
  ```bash
  # 自动字幕（主路径，英文示例可按视频语言改 --sub-langs）
  yt-dlp --skip-download --write-auto-subs --write-subs --sub-langs "en.*" --sub-format vtt --no-playlist --retries 1 -o "<tmp_dir>/%(id)s.%(ext)s" "https://www.youtube.com/watch?v=<video_id>"
  # 原 json3 sidecar（需要精确事件时间戳时）
  yt-dlp --skip-download --write-auto-subs --write-subs --sub-langs "en.*" --sub-format json3 --no-playlist -o "<tmp_dir>/%(id)s.%(ext)s" "https://www.youtube.com/watch?v=<video_id>"
  ```
  注意：YouTube 带 `[mm:ss]` 的文本行要核对时间码 `< works.duration` 且为该引文所在行起始时间码；YouTube 对高频匿名请求会回 `HTTP 429`，遇到即停、不绕限流。平台标 `subtitle_available=True` 但采集端只落了简介的索引作品（当前库内 YouTube 有 116 部）属 `subtitle_not_applicable`，**不算字幕已提取、不进字幕 digest**。

### 字幕链范围（SPEC §5.5 + Captain 07:50 裁定，HC §20，覆盖 `CLEANING_RULES.md` §4.7 L371 字面）
进入字幕 digest / 存根链的作品必须**同时满足**：
1. `content_status == "已获取字幕"` 或 `content_status_flags` 含 `"已获取字幕"`；
2. `subtitle_available is not False` 且 `text_storage_state != 'cleaned_public_text'` 且 `transcript_method != 'public_web_text'`；
3. `full_text_path` 指向真实非空文本文件。

当前主库字幕链分母 = **77（B站 53 + YouTube 24）**，`subtitle_digests` 77 行覆盖 100%。**公开正文深拆（如豆瓣读书/知乎长文 `已完成深度分析` + `public_web_text`）不是视频字幕，不进字幕 digest，其正文 `.txt` 受保护不被存根化。** 字幕归纳与原文最长公共连续子串须 `<15` 汉字（除 `key_quotes` 短引外），原 `.txt` 由清洗阶段（t36）覆写为 ≤300B 6 键 KV 存根（`work_id, digest, source_char_count, clean_char_count, source_sha256, status`）。

## 3. 评论采样优先口径（用户追加第 ② 条）

- 优先抓长评论与公开排序分层（`top` / `new` 尽量兼顾，标 `top_like` / `latest` / `normal`），字段必须含 `text_length`（去空白字符数）、`is_long_comment`（布尔，`text_length>=50`）、`sampling_priority`（`P1_long` ≥50、`P2_medium` 20–49、`P3_short` <20）。
- 评论匿名化：正文内 `@昵称` 改 `@匿名用户`，不存昵称/UID/IP/头像；只把清洗后的 `_clean/comments_clean.jsonl` 导入 `comment_samples`，`water_comments_removed.jsonl` 只作台账勿双计（详见 `references/audience-analysis.md`）。

## 4. active 8 平台逐一采集方法

### 4.1 B站（`bili`）
- 详情与字幕：`bili video <BV> -s -st --json`（`-s` 字幕、`-st` 附加/统计参数以本机 `bili video --help` 实际为准；本轮已实测退出码 0 且 `subtitle.text` 可用）。
- 用户搜索：`bili search "<词>" --type user --json` 做同名核查与发现；视频搜索：`--type video`。
- 评论：公开评论采集后去水军（哈哈/666/纯表情/无意义短评），长评论优先；MediaCrawler B站采集须走 `staging/_shared/run_mc.py` 安全运行器与隔离 Profile（不得占用户窗口）。
- 播放/弹幕/点赞为观测时点快照（`observed_at`），不可跨时点当固定值。

### 4.2 YouTube（`youtube`）
- 字幕与元数据：`yt-dlp`（上述命令）；YouTube 不支持 MediaCrawler（`media_crawler_supported=False`），不要为省事关 Chrome 用用户 Profile 接管。
- 评论：实测 `yt-dlp <url> --write-comments --skip-download` 可公开抓取；用 `--extractor-args` 限制数量与排序切片时记录 `exit_code` 与抓取参数；原始 `.info.json` 含 `author` 字段——**只在 `/tmp` 内存/临时提取非身份字段后删除**，LIB 内零评论者身份缓存。匿名化后用 `sha256(text+"|"+work_id)[:16]` 或上游稳定键生成 `comment_key` 并去重。

### 4.3 知乎（`zhihu`）、微博（`wb`）
- MediaCrawler 支持平台：只在任务授权 Profile 与窗口内运行，批量带限速，写自己的 `staging/<key>/`，绝不直接写主库。
- 知乎长回答/文章若已取得公开正文，标 `transcript_method="public_web_text"`、`text_storage_state="cleaned_public_text"`（公开正文），可与字幕链区分；公开正文深拆允许标 `已完成深度分析`，但 flags 不加 `已获取字幕`。
- 微博长文与短评区分主贴正文与评论样本；评论空文本、被删/审核中条目在原始台账过滤，水位评论按官方 `classify_water` 清洗。

### 4.4 微信读书（`weread`）与豆瓣读书（`douban_book`）、豆瓣电影（`douban_movie`）
- **微信读书**：公开书籍划线、书评正文与公开评论；划线是文字不是字幕，绝不动 `weread/texts`（清洗阶段也规定绝不动）。
- **豆瓣读书真实案例（重要经验）**：桌面 `book.douban.com` HTML 对书评列表页返回 `403`，随后返回 `429` 且跳 `https://sec.douban.com/c?r=...` 安全验证页。处理：**主动停止 HTML 抓取、未绕验证**，改用豆瓣移动端公开匿名 JSON `https://m.douban.com/rexxar/api/v2/book/<subject_id>/reviews`（书评列表）、`.../review/<review_id>`（书评全文详情）、`.../review/<review_id>/comments?order_by=hot`（公开热序评论）。请求无 Cookie，使用公开移动端 Safari User-Agent 与公开 Referer。
  - 接口 `author.uid`、昵称、星标 `rating.star_count`（注意 `star_count` 可能为 `null` 表示未打星；若正文自述星数与 API 星标不一致，两者如实记录并加注）、`comment.likes`（公开有用数）、`create_time`（发布日期）均保留原值。
  - `full_text` 由详情 JSON 的 HTML 转段落文本（`<br>`→换行、`</p>`→换行、去标签）保留原非空段落，便于引用定位「非空段 Pk」。原始响应 JSON 全部归档 `staging/douban_book/raw_public/`。
  - 豆瓣读书/豆瓣电影都是**文字书评/影评正文**，`transcript_method="public_web_text"`；长评论书评比 1 句话短评更适合精读，但仍应纳入非 5 星与 1–2 星批评观点避免只挑好评。
- **豆瓣电影**：公开影评/短评，同样区分全文影评与短评论；未绕过限流。

### 4.5 Reddit（`reddit`）
- 公开匿名方式（如 Keenable 公开索引或授权公开接口），严禁直连绕 `humanity` 验证、不用镜像站绕墙。
- 正文分级诚实：能获取 OP 连续正文块的标 `已获取正文` 与 `full_text`；只拿到公开索引片段的标 `部分可访问`、`summary_only`、`score_provisional=1`（`snippet_only`）。区分 `op_body` 与 `anonymous_discussion_reply_excerpt`（讨论者发言片段，非 OP 主楼，需在元数据和文件头显著标明 `segment_role`）。
- 匿名化剥离 `u/` 用户名、`/user/` 链接与用户名关联分；无法稳定获取公开评论 URL 精确定位时注明来源证据与局限。Reddit 公开渠道无稳定 `latest` 评论流时 `latest` 层如实为 0（不编时间序）。

## 5. pending 2 / skipped 2 / out 5 平台边界

- **小红书（`xhs`）、抖音（`dy`）**：`pending_low_freq`，每小时 ≤1 次，只作低频候选补全；其博主数不计入 active 8 的 ≥30 达标分母。MediaCrawler 风控（滑块/短信验证）出现即停。
- **快手、贴吧**：已按用户指令跳过（cancelled）；不得再为补缺去采集，不在平台报告里列进 active 表格，只在 `skipped 2：用户指示跳过，不计分` 处单列。`staging/kuaishou` 里历史失败 MC 批次遗留的少量非评论文件不影响清洗统计排除规则。
