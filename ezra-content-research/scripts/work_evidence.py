#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ezra-content-research: 作品证据层级核查——区分深拆、字幕 digest/存根、公开正文、节选与仅索引，防冒充精读。"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import os
import sqlite3

from query_library import DEFAULT_LIB_ROOT, load_normalize

nl = load_normalize()


def parse_subtitle_stub(path):
    """≤300B 的 6 键字幕指针存根解析统一复用 normalize.read_stub_info。"""
    info = nl.read_stub_info(path) if path else None
    return info.get("kv") if info else None


def inspect_row(row, lib_root):
    wid = row["work_id"]
    ftp = row.get("full_text_path")
    abs_txt = None
    if ftp:
        abs_txt = ftp if ftp.startswith("/") else os.path.join(lib_root, ftp)
    stub_kv = parse_subtitle_stub(abs_txt) if abs_txt else None
    file_exists = bool(abs_txt and os.path.isfile(abs_txt))
    file_bytes = os.path.getsize(abs_txt) if file_exists else 0
    ft_chars = len(row.get("full_text") or "")
    exc_chars = len(row.get("text_excerpt") or "")
    md_path = row.get("deep_analysis_md_path")
    abs_md = (md_path if md_path and md_path.startswith("/") else os.path.join(lib_root, md_path)) if md_path else None
    has_deep_md = bool(abs_md and os.path.isfile(abs_md) and os.path.getsize(abs_md) > 100)
    has_digest = bool(row.get("has_digest_row") or row.get("subtitle_digest_text") or row.get("subtitle_digest_json"))

    if row.get("analysis_depth") == "deep_12dim" and has_deep_md and (ft_chars or has_digest):
        level = "deep_12dim_report_plus_source"
        basis = "真实 12 维深拆报告（analysis_reports/deep_md）+ 对应正文或字幕 digest 证据"
        allowed = "可引用深拆维度结论并回溯短引；引用原句时优先核对逐字短引与对应正文/字幕 digest"
    elif stub_kv is not None:
        level = "subtitle_stubbed_digest_only_on_disk"
        basis = "原字幕 .txt 已在 t36 清洗后覆写为 ≤300B 指针存根（source_sha256 留存），磁盘可读字幕内容为 subtitle_digests 归纳与短引"
        allowed = "基于 subtitle_digests（概括、要点、逐字短引与情绪曲线）与 works 元数据分析；如需逐字复算须凭 source_sha256 公开重取核验"
    elif has_digest:
        level = "subtitle_digest"
        basis = "有字幕归纳，可读范围以归纳与核过的短引为限"
        allowed = "可分析归纳内容，不能据此声称通读字幕或看过影片"
    elif row.get("analysis_depth") in ("metadata_only", "summary_only"):
        level = "index_or_description_only"
        basis = "仅确认索引或摘要，字数与磁盘大小均不能证明完整性"
        allowed = "限于题名和简介，原作内容待核"
    elif row.get("transcript_method") == "public_web_text" and ft_chars and row.get("analysis_depth") == "full_text":
        level = "public_web_text_full"
        basis = "公开网页正文（书评/影评/文章全文），非视频字幕"
        allowed = "可通读本地公开正文并做逐段文本分析（不得把公开正文标记为视频字幕或画面分析）"
    elif ft_chars and row.get("analysis_depth") == "full_text":
        level = "full_text_or_subtitle_file_present"
        basis = "本地存在非存根全文/字幕文本"
        allowed = "基于本地全文字本分析，注明 transcript_method 与 ASR 同音误差可能"
    elif exc_chars or ft_chars:
        level = "excerpt_only"
        basis = f"仅有 text_excerpt 节选（{exc_chars} 字符）或摘要"
        allowed = "只能引用节选可见内容并明确标注为节选分析，不能外推全片/全文结构"
    else:
        level = "index_or_description_only"
        basis = "仅索引标题/简介/标签（metadata_only 或 summary_only）"
        allowed = "仅允许分析标题、简介承诺与包装定位，正片结构/情节走向必须标未验证"

    forbidden = []
    if level in ("excerpt_only", "index_or_description_only") or row.get("analysis_depth") in ("metadata_only", "summary_only"):
        forbidden.append("禁止仅凭简介或节选声称通读全文/看完原片或已精读")
    if has_digest:
        forbidden.append("字幕归纳与研究报告均不证明已看原片或读过完整字幕")
    if stub_kv is not None:
        forbidden.append("禁止把 ≤300B 存根文件当成原字幕全文文件统计字数或当断链报错（这是清洗方案 B 预期结果）")
    forbidden.append("禁止把模型转述或 researcher 判断冒充作者原话；观众评论须标匿名反馈与样本偏差")

    out = {
        "work_id": wid, "title": row["title"], "platform": row["platform"], "platform_code": row.get("platform_code"),
        "original_url": row["original_url"], "publish_date": row.get("publish_date"), "duration": row.get("duration"),
        "content_status": row.get("content_status"), "analysis_depth": row.get("analysis_depth"),
        "transcript_method": row.get("transcript_method"), "quality_score": row.get("quality_score"),
        "score_provisional": row.get("score_provisional"), "quality_grade": row.get("quality_grade"),
        "source_kind": "subtitle_digest" if has_digest else ("text_present" if ft_chars else "index_or_excerpt"),
        "evidence_level": level, "full_text_path": ftp, "full_text_file_exists": file_exists, "full_text_file_bytes": file_bytes,
        "is_subtitle_pointer_stub": stub_kv is not None, "db_full_text_chars": ft_chars, "text_excerpt_chars": exc_chars,
        "has_deep_analysis_md": has_deep_md, "deep_analysis_md_path": md_path if has_deep_md else None,
        "has_subtitle_digest": has_digest, "subtitle_digest_path": row.get("subtitle_digest_path") if has_digest else None,
        "recommended_evidence_basis": basis, "allowed_analysis_scope": allowed, "forbidden_claims": forbidden,
    }
    return out


def run_lookup(db_path, lib_root, work_ids=None, platform=None, limit=10):
    conn = sqlite3.connect(f"file:{os.path.abspath(db_path)}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    sql = ("SELECT w.*, (SELECT 1 FROM subtitle_digests s WHERE s.work_id = w.work_id) AS has_digest_row "
           "FROM works w WHERE 1=1")
    params = []
    if work_ids:
        marks = ",".join("?" for _ in work_ids)
        sql += f" AND w.work_id IN ({marks})"; params.extend(work_ids)
    if platform:
        sql += " AND (w.platform_code = ? OR w.platform = ?)"; params.extend([platform, platform])
    sql += " ORDER BY COALESCE(w.quality_score, -1) DESC, w.work_id ASC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [inspect_row(dict(r), lib_root) for r in rows]


def main(argv=None):
    p = argparse.ArgumentParser(description="核查作品可读证据层级（只读 mode=ro），防把索引/存根误当原片全文。")
    p.add_argument("--db", default=None)
    p.add_argument("--library-root", default=None)
    p.add_argument("--work-id", action="append", default=[], help="指定 work_id（可多次）")
    p.add_argument("--platform", default=None)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args(argv)
    lib_root = os.path.abspath(args.library_root or os.environ.get("EZRA_CONTENT_LIBRARY_ROOT") or DEFAULT_LIB_ROOT)
    db = os.path.abspath(args.db or os.environ.get("EZRA_CONTENT_DB") or os.path.join(lib_root, "database", "content_library.sqlite"))

    if args.selftest:
        # 覆盖深拆、字幕存根 digest、公开正文、仅索引四类
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        samples = []
        for label, q in (
            ("deep", "SELECT work_id FROM works WHERE analysis_depth='deep_12dim' LIMIT 1"),
            ("stub", "SELECT w.work_id FROM works w JOIN subtitle_digests s ON s.work_id=w.work_id WHERE w.analysis_depth != 'deep_12dim' ORDER BY w.work_id LIMIT 1"),
            ("public", "SELECT work_id FROM works WHERE transcript_method='public_web_text' LIMIT 1"),
            ("index", "SELECT work_id FROM works WHERE analysis_depth IN ('metadata_only','summary_only') LIMIT 1"),
        ):
            r = conn.execute(q).fetchone()
            if r: samples.append((label, r[0]))
        conn.close()
        rows_out = []
        checks = {}
        for label, wid in samples:
            r = run_lookup(db, lib_root, work_ids=[wid])[0]
            rows_out.append(r)
            checks[label] = (r["is_subtitle_pointer_stub"] if label == "stub" else True)
            if label == "index":
                checks["index_has_forbidden"] = len(r["forbidden_claims"]) > 0 and "索引" in r["recommended_evidence_basis"] or "节选" in r["recommended_evidence_basis"] or "未验证" in r["allowed_analysis_scope"]
        ok = len(rows_out) >= 3 and all(checks.values()) and all(r["forbidden_claims"] for r in rows_out)
        print(json.dumps({"selftest": "passed" if ok else "failed", "checked_levels": [r["evidence_level"] for r in rows_out], "checks": checks}, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    items = run_lookup(db, lib_root, work_ids=args.work_id or None, platform=args.platform, limit=args.limit)
    print(json.dumps({"count": len(items), "works": items}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
