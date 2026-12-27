#!/usr/bin/env python3
"""选题 B 的证据单。由 query_library.py --brief 调用，只接受能回到本次材料的评阅。"""
import json
import sqlite3
from pathlib import Path

from work_evidence import run_lookup

WEIGHTS = {"相关": 30, "深度": 15, "情绪": 15, "可靠": 15, "新意": 10, "画面": 10, "受众": 5}


def assess(scores):
    if not isinstance(scores, dict) or set(scores) != set(WEIGHTS):
        raise ValueError("请填写七维分，无法判断的维度写 null")
    if any(v is not None and (type(v) is not int or not 1 <= v <= 10) for v in scores.values()):
        raise ValueError("每项限 1–10 整数或 null")
    known = [k for k, v in scores.items() if v is not None]
    coverage = sum(WEIGHTS[k] for k in known)
    mean = sum(scores[k] * WEIGHTS[k] for k in known) / coverage if coverage else None
    return mean, coverage


def brief(data, db, root, review_file=None):
    topic = data["query"]["topic"]
    if not topic or len(data["query"]["topics"]) != 1:
        raise ValueError("选题单每次需要一个明确题目，多个角度可用 --focus")
    works = {r["work_id"]: r for r in data["representative_works"]}
    refs = {r["work_id"]: r["original_url"] for r in data["source_references"]}
    if set(works) != set(refs) or any(not url or url != works[wid]["original_url"] for wid, url in refs.items()):
        raise ValueError("作品与来源不对应，停止交接")
    evidence = run_lookup(db, root, list(works), limit=len(works)) if works else []
    info = {e["work_id"]: e for e in evidence}
    if set(info) != set(works):
        raise ValueError("本次来源缺少库内记录")
    matched = data["matched_topics"]
    result = {"题目": topic, "检索概念": data["query"]["focus_groups"],
              "检索方式": data["query"]["match_mode"], "覆盖说明": data["query"]["coverage_note"],
              "候选": [], "支持": [], "反证": [], "启发": [], "排除": [],
              "反向待查": [{"母题号": m["theme_id"], "研究假设": m["counter_hypothesis"]}
                          for m in matched if m.get("counter_hypothesis")][:3],
              "原始资料待补": True, "适用范围": "仅用于文字研究。书评不能证明书中事实，匿名评论不能代表所有观众。"}
    for wid, w in works.items():
        result["候选"].append({"work_id": wid, "题名": w["title"], "链接": refs[wid],
            "材料": info[wid]["source_kind"], "层级": info[wid]["evidence_level"],
            "命中位置": w["core_excerpt_source"], "待核片段": w["core_excerpt"]})
    reviews = []
    if review_file:
        obj = json.loads(Path(review_file).read_text(encoding="utf-8"))
        if not isinstance(obj, dict) or obj.get("题目") != topic or not isinstance(obj.get("评阅"), list):
            raise ValueError("评阅必须绑定当前选题")
        reviews = obj["评阅"]
    used = set()
    conn = sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro", uri=True)
    try:
        for row in reviews:
            if not isinstance(row, dict):
                raise ValueError("评阅项格式错误")
            wid, role, reason = row.get("work_id"), row.get("用途"), row.get("理由")
            if wid not in works or wid in used or role not in ("支持","反证","启发","排除"):
                raise ValueError("评阅的作品不在本次结果内、重复或用途无效")
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("需要逐条说明取舍和适用范围")
            used.add(wid)
            item = {"work_id": wid, "链接": refs[wid], "评阅判断": reason}
            if role in ("支持", "反证"):
                mean, coverage = assess(row.get("评分"))
                anchor = row.get("定位")
                if not isinstance(anchor, str) or not 6 <= len(anchor.strip()) <= 60 or len(anchor) > 60:
                    raise ValueError("支持和反证需 6–60 字连续定位片段")
                full, digest = conn.execute("""SELECT w.full_text,s.digest_text FROM works w
                    LEFT JOIN subtitle_digests s USING(work_id) WHERE w.work_id=?""", (wid,)).fetchone()
                source = next((k for k,v in (("正文",full),("字幕归纳",digest)) if v and anchor in v), None)
                if not source or works[wid]["analysis_depth"] in ("metadata_only","summary_only"):
                    raise ValueError("定位未命中可用正文或字幕归纳，摘要与索引只能作线索")
                item.update(定位=anchor, 依据=source, 加权分=round(mean, 3) if mean is not None else None, 覆盖率=coverage)
                if (row["评分"]["相关"] or 0) < 8 or (row["评分"]["可靠"] or 0) < 8 or mean < 8:
                    role = "启发" if mean is None or mean >= 7 else "排除"
                    item["分流"] = "未满足相关、可靠或加权分条件"
                else:
                    item["级别"] = "待补评分" if coverage < 100 else ("核心" if mean >= 9 else "重点")
            result[role].append(item)
    finally:
        conn.close()
    for key in ("支持","反证"):
        result[key].sort(key=lambda x: -x["加权分"])
    accepted = {r["work_id"] for k in ("支持","反证") for r in result[k]}
    result["原始资料待补"] = not bool(result["支持"])
    result["核查提醒"] = "入选只代表对当前研究判断有用。涉及具体作品、数字或事实，另行回查原始出处。"
    result["待查反例"] = not bool(result["反证"])
    result["待核受众"] = [a for a in data["audience_insights"] if a["work_id"] in accepted and a.get("is_inferred") == 0]
    result["待评数"] = len(works) - len(used)
    return result
