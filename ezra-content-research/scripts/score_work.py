#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ezra-content-research: 9 维质量评分精确复算（直接调用 normalize.compute_scores / quality_grade_for）。"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import random

from query_library import load_normalize

nl = load_normalize()
SCORE_WEIGHTS = nl.SCORE_WEIGHTS
FULL_CONTENT_STATUSES = nl.FULL_CONTENT_STATUSES
quality_grade_for = nl.quality_grade_for
compute_scores = nl.compute_scores


def main(argv=None):
    p = argparse.ArgumentParser(description="9 维评分精确计算：支持 --input-json 字符串、--file JSON 文件或 --selftest。")
    p.add_argument("--input-json", default=None, help='例：{"sub_scores":{"thought_literary_depth":9,...},"content_status":"已获取正文"}')
    p.add_argument("--file", default=None, help="JSON 文件（单条对象或对象数组）")
    p.add_argument("--selftest", action="store_true", help="固定判例 + 与 LIB normalize.compute_scores 200 随机向量交叉比对（若库可用）")
    args = p.parse_args(argv)

    if args.selftest:
        fixed = [
            ({"thought_literary_depth": 9, "emotional_insight": 8, "chinese_copy_quality": 9, "narrative_structure": 8, "original_viewpoint": 8, "audience_resonance": 7, "visual_adaptability": 7, "spread_performance": 5, "transferability": 8}, "已获取正文"),
            ({"thought_literary_depth": 9, "emotional_insight": 8, "chinese_copy_quality": 9}, "已获取字幕"),  # coverage=0.45 <0.6 -> prov=1
            ({"thought_literary_depth": 8, "emotional_insight": 8, "chinese_copy_quality": 8, "narrative_structure": 8}, "已获取正文"),  # coverage=0.60, prov=0
            ({"thought_literary_depth": 8, "emotional_insight": 8}, "已建立索引"),  # 非全文态 prov=1
            ({}, "已建立索引"),  # score None
        ]
        results = [compute_scores(s, cs) for s, cs in fixed]
        ok_fixed = (results[0]["score_coverage"] == 1.0 and results[0]["score_provisional"] == 0
                    and results[1]["score_coverage"] == 0.45 and results[1]["score_provisional"] == 1
                    and results[2]["score_coverage"] == 0.6 and results[2]["score_provisional"] == 0
                    and results[3]["score_provisional"] == 1 and results[4]["quality_score"] is None)
        cross_n = 0
        cross_ok = True
        try:
            rng = random.Random(20261224)
            statuses = list(FULL_CONTENT_STATUSES) + ["已建立索引", "部分可访问", "已发现"]
            keys = list(SCORE_WEIGHTS.keys())
            for _ in range(200):
                sub = {k: (rng.randint(10, 100) / 10.0 if rng.random() > 0.25 else None) for k in keys if rng.random() > 0.15}
                cs = rng.choice(statuses)
                a = compute_scores(sub, cs)
                b = nl.compute_scores(sub, cs)
                cross_n += 1
                if a != b:
                    cross_ok = False
        except Exception as e:
            cross_ok = False
        ok = ok_fixed and cross_ok and cross_n == 200
        print(json.dumps({"selftest": "passed" if ok else "failed", "fixed_cases_ok": ok_fixed,
                          "cross_checked_against_normalize_vectors": cross_n, "cross_match_all": cross_ok,
                          "quality_grade_boundaries": {"9.0": quality_grade_for(9.0), "8.99": quality_grade_for(8.99), "8.0": quality_grade_for(8.0), "7.0": quality_grade_for(7.0), "6.0": quality_grade_for(6.0), "5.99": quality_grade_for(5.99)}}, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    payload = None
    if args.input_json:
        payload = json.loads(args.input_json)
    elif args.file:
        payload = json.load(open(args.file, encoding="utf-8"))
    if payload is None:
        raise SystemExit("请提供 --input-json、--file 或 --selftest")
    items = payload if isinstance(payload, list) else [payload]
    out = []
    for item in items:
        sub = item.get("sub_scores", item)
        res = compute_scores(sub, item.get("content_status"), item.get("analysis_depth"))
        notes = item.get("sub_score_notes")
        res["evidence_check"] = "已附 sub_score_notes 证据" if isinstance(notes, dict) and len(notes) >= 1 else "未提供 sub_score_notes：正式入库前必须为每个非空评分维度补充具体原文/评论/指标证据"
        out.append(res)
    print(json.dumps(out[0] if not isinstance(payload, list) else out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
