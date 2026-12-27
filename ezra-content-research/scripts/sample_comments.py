#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ezra-content-research: 长评论优先的只读匿名评论抽样（seed 固定可复现、隐私正则过滤、不输出作者字段）。"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import os
import random
import sqlite3

from query_library import DEFAULT_LIB_ROOT, load_normalize

nl = load_normalize()


def run_query(db_path, work_id=None, creator=None, platform=None, min_text_length=50, limit=20, seed=20261224):
    conn = sqlite3.connect(f"file:{os.path.abspath(db_path)}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    sql = ("SELECT cs.comment_key, cs.work_id, cs.platform, cs.layer, cs.like_count, cs.text, cs.text_length, "
           "cs.is_long_comment, cs.sampling_priority, w.title, w.original_url "
           "FROM comment_samples cs JOIN works w ON w.work_id = cs.work_id "
           "WHERE COALESCE(cs.is_water, 0) = 0")
    params = []
    if work_id:
        sql += " AND cs.work_id = ?"; params.append(work_id)
    if creator:
        sql += " AND (w.creator_id = ? OR w.creator_id IN (SELECT creator_id FROM creators WHERE creator_name LIKE ?))"
        params.extend([creator, f"%{creator}%"])
    if platform:
        sql += " AND (w.platform_code = ? OR cs.platform = ?)"; params.extend([platform, platform])
    sql += " ORDER BY cs.comment_key ASC"
    rows = [dict(r) for r in conn.execute(sql, params)]
    conn.close()

    candidates_long = []
    candidates_short = []
    privacy_excluded = 0
    for r in rows:
        if nl.privacy_hit(r["text"]):
            privacy_excluded += 1
            continue
        if r["text_length"] is not None and r["text_length"] >= min_text_length:
            candidates_long.append(r)
        else:
            candidates_short.append(r)

    rng = random.Random(seed)
    picked_long = rng.sample(candidates_long, min(limit, len(candidates_long)))
    backfill_needed = max(0, limit - len(picked_long))
    rng2 = random.Random(seed + 1)
    picked_short = rng2.sample(candidates_short, min(backfill_needed, len(candidates_short))) if backfill_needed else []

    out_items = []
    for tag, group in (("long_target", picked_long), ("short_backfill", picked_short)):
        for r in group:
            clean_text = nl.anonymize_text(r["text"])
            out_items.append({
                "comment_key": r["comment_key"], "work_id": r["work_id"], "title": r["title"], "original_url": r["original_url"],
                "platform": r["platform"], "layer": r["layer"], "text_length": r["text_length"],
                "is_long_comment": bool(r["is_long_comment"]), "sampling_priority": r["sampling_priority"],
                "like_count": r["like_count"], "sample_pool": tag, "quote_display": f"@匿名用户：{clean_text}",
            })
    n = len(out_items)
    long_n = sum(1 for x in out_items if x["is_long_comment"])
    layers = {}
    prios = {}
    for x in out_items:
        layers[x["layer"]] = layers.get(x["layer"], 0) + 1
        prios[x["sampling_priority"]] = prios.get(x["sampling_priority"], 0) + 1
    return {
        "seed": seed, "requested_limit": limit, "min_text_length_target": min_text_length,
        "eligible_pool_after_privacy_filter": {"long_pool": len(candidates_long), "short_pool": len(candidates_short), "privacy_excluded": privacy_excluded},
        "returned_count": n, "sample_long_comment_count": long_n,
        "sample_long_comment_ratio": round(long_n / n, 4) if n else 0.0,
        "short_backfill_count": len(picked_short),
        "sample_layer_distribution": layers, "sample_priority_distribution": prios,
        "bias_note": nl.BIAS_NOTE,
        "long_priority_disclosure": "优先抽取 text_length>=50（is_long_comment=true，P1_long）长评论，不足配额时用短评补足并显式计入 short_backfill_count，绝不把短评冒充长评；抽样仅含匿名文本，不含昵称/UID/author_hash10。",
        "samples": out_items,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="长评论优先匿名评论抽样（只读 mode=ro，不输出评论者身份字段）。")
    p.add_argument("--db", default=None)
    p.add_argument("--library-root", default=None)
    p.add_argument("--work-id", default=None)
    p.add_argument("--creator", default=None)
    p.add_argument("--platform", default=None, help="platform_code（如 bili/youtube/weread）或中文平台名")
    p.add_argument("--min-text-length", type=int, default=50)
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--seed", type=int, default=20261224)
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args(argv)
    lib_root = args.library_root or os.environ.get("EZRA_CONTENT_LIBRARY_ROOT") or DEFAULT_LIB_ROOT
    db = args.db or os.environ.get("EZRA_CONTENT_DB") or os.path.join(lib_root, "database", "content_library.sqlite")

    if args.selftest:
        s0 = nl.sha256_file(db)
        r1 = run_query(db, limit=20)
        r2 = run_query(db, limit=20)
        same = [x["comment_key"] for x in r1["samples"]] == [x["comment_key"] for x in r2["samples"]]
        pii_in_out = any(nl.privacy_hit(x["quote_display"].replace("@匿名用户", "")) for x in r1["samples"])
        ok = r1["returned_count"] == 20 and r1["short_backfill_count"] == 0 and same and not pii_in_out and nl.sha256_file(db) == s0
        print(json.dumps({"selftest": "passed" if ok else "failed", "deterministic_same_seed": same,
                          "returned_count": r1["returned_count"], "sample_long_comment_ratio": r1["sample_long_comment_ratio"],
                          "pii_hits_in_output": int(pii_in_out), "db_sha256_unchanged": nl.sha256_file(db) == s0}, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    res = run_query(db, work_id=args.work_id, creator=args.creator, platform=args.platform,
                    min_text_length=args.min_text_length, limit=args.limit, seed=args.seed)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
