#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ezra-content-research: 只读统计知识库实际覆盖（active 8 / pending 2 / skipped 2 单列，绝不调用 nl.platform_targets*）。"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import os
import sqlite3

from query_library import DEFAULT_LIB_ROOT, load_normalize

nl = load_normalize()
ACTIVE_8 = {c: nl.CANONICAL_PLATFORM_NAME[c] for c in nl.ACTIVE_PLATFORM_CODES}
PENDING_2 = {c: nl.CANONICAL_PLATFORM_NAME[c] for c in nl.PENDING_PLATFORM_CODES}
SKIPPED_2 = {c: nl.CANONICAL_PLATFORM_NAME[c] for c in nl.SKIPPED_PLATFORM_CODES}
OUT_5 = list(nl.OUT_OF_SCOPE_NAMES)


def collect(db_path, target_min=30):
    db_path = os.path.abspath(db_path)
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    tbls = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def cnt(t):
        return conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] if t in tbls else None

    cr_by_pc = {r[0]: r[1] for r in conn.execute("SELECT platform_code, COUNT(*) FROM creators GROUP BY platform_code")}
    cr_primary = {r[0]: r[1] for r in conn.execute(
        "SELECT c.platform_code, COUNT(*) FROM creators c JOIN accounts a ON a.creator_id=c.creator_id AND a.is_primary=1 GROUP BY c.platform_code"
    )} if "accounts" in tbls else cr_by_pc

    active_rows = {}
    for pc, name in ACTIVE_8.items():
        n = cr_by_pc.get(pc, 0)
        active_rows[pc] = {
            "platform": name, "creator_count": n, "primary_account_count": cr_primary.get(pc, 0),
            "target_min": target_min, "meets_target": n >= target_min,
            "actual_or_reason": f"实际建档 {n} 位（{'达标' if n >= target_min else '低于目标，须在档案/报告中写明实际数与平台可访问性或风控原因'}）",
        }
    pending_rows = {}
    for pc, name in PENDING_2.items():
        pending_rows[pc] = {"platform": name, "creator_count": cr_by_pc.get(pc, 0), "scope": "pending_low_freq", "note": "待定低频平台（每小时≤1次），不计入 active 8 达标分子分母"}
    skipped_rows = {}
    for pc, name in SKIPPED_2.items():
        skipped_rows[pc] = {"platform": name, "creator_count": cr_by_pc.get(pc, 0), "scope": "skipped", "note": "用户指示跳过，不计分（不进分子分母，不补缺）"}

    cs_total = cnt("comment_samples")
    cs_long = conn.execute("SELECT COUNT(*) FROM comment_samples WHERE is_long_comment=1").fetchone()[0] if cs_total is not None else None
    layer_dist = {r[0]: r[1] for r in conn.execute("SELECT layer, COUNT(*) FROM comment_samples GROUP BY layer")} if cs_total is not None else {}
    works_status = {r[0]: r[1] for r in conn.execute("SELECT content_status, COUNT(*) FROM works GROUP BY content_status ORDER BY 2 DESC")} if "works" in tbls else {}
    sub_by_plat = {r[0]: r[1] for r in conn.execute("SELECT w.platform, COUNT(*) FROM subtitle_digests s JOIN works w ON w.work_id = s.work_id GROUP BY w.platform")} if ("subtitle_digests" in tbls and "works" in tbls) else {}

    out = {
        "db_path": db_path,
        "db_size_bytes": os.path.getsize(db_path),
        "scope_rule": "HC §21：active 8 每平台目标≥30（可适当减少但须写明实际数与原因）；pending 2 待定低频；skipped 2 用户指示跳过不计分；out 5 不采集。平台口径取自 normalize.py 单一来源；本工具按实际行数统计，不调用 nl.platform_targets* 作分母。",
        "active_8": active_rows,
        "active_8_total_creators": sum(v["creator_count"] for v in active_rows.values()),
        "active_8_all_meet_target": all(v["meets_target"] for v in active_rows.values()),
        "pending_low_freq_2": pending_rows,
        "skipped_2": skipped_rows,
        "out_5_not_collected": OUT_5,
        "works_total": cnt("works"),
        "works_by_content_status": works_status,
        "comment_samples_total": cs_total,
        "comment_samples_long_count": cs_long,
        "long_comment_ratio": round(cs_long / cs_total, 4) if cs_total else None,
        "comment_layer_distribution": layer_dist,
        "comments_removed_audit_only": cnt("comments_removed"),
        "subtitle_digests_total": cnt("subtitle_digests"),
        "subtitle_digests_by_platform": sub_by_plat,
        "deep_reports_analysis_reports_table": cnt("analysis_reports"),
        "deep_12dim_works": conn.execute("SELECT COUNT(*) FROM works WHERE analysis_depth='deep_12dim'").fetchone()[0] if "works" in tbls else None,
        "themes_total": cnt("themes"),
        "work_themes_total": cnt("work_themes"),
        "audience_insights_total": cnt("audience_insights"),
    }
    conn.close()
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="只读输出知识库真实覆盖与分层统计（mode=ro）。")
    p.add_argument("--db", default=None)
    p.add_argument("--library-root", default=None)
    p.add_argument("--target-min", type=int, default=30, help="active 平台博主档案目标下限（默认 30）")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args(argv)
    lib_root = args.library_root or os.environ.get("EZRA_CONTENT_LIBRARY_ROOT") or DEFAULT_LIB_ROOT
    db = args.db or os.environ.get("EZRA_CONTENT_DB") or os.path.join(lib_root, "database", "content_library.sqlite")
    sha0 = nl.sha256_file(db)
    data = collect(db, args.target_min)
    data["db_sha256"] = sha0
    if args.selftest:
        ok = (data["works_total"] > 0 and data["comment_samples_total"] > 0 and len(data["active_8"]) == 8
              and data["skipped_2"]["ks"]["creator_count"] == 0 and data["skipped_2"]["tieba"]["creator_count"] == 0
              and nl.sha256_file(db) == sha0)
        print(json.dumps({"selftest": "passed" if ok else "failed", "db_sha256_unchanged": nl.sha256_file(db) == sha0,
                          "active_8_total_creators": data["active_8_total_creators"],
                          "active_8_all_meet_target": data["active_8_all_meet_target"],
                          "works_total": data["works_total"], "comment_samples_total": data["comment_samples_total"]}, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
