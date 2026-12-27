#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ezra-content-research: 调用知识库统一检索接口 search.py（严格只读，不写 search_logs），校验 14 键输出。"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

_next_to_skill = Path(__file__).resolve().parents[2] / "Ezra-Content-Library"
DEFAULT_LIB_ROOT = str(_next_to_skill if (_next_to_skill/"scripts/search.py").is_file()
                       else Path.home()/"Documents/Codex/视频/Ezra-Content-Library")


def load_normalize(lib_root=None):
    """导入 LIB 的 normalize.py（平台口径、存根解析、隐私、评分、文件摘要的唯一来源）。"""
    root = os.path.abspath(lib_root or os.environ.get("EZRA_CONTENT_LIBRARY_ROOT") or DEFAULT_LIB_ROOT)
    scripts = os.path.join(root, "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import normalize
    return normalize


def resolve_paths(args):
    lib_root = args.library_root or os.environ.get("EZRA_CONTENT_LIBRARY_ROOT") or DEFAULT_LIB_ROOT
    db = args.db or os.environ.get("EZRA_CONTENT_DB") or os.path.join(lib_root, "database", "content_library.sqlite")
    lib_root = os.path.abspath(lib_root)
    db = os.path.abspath(db)
    search_py = os.path.join(lib_root, "scripts", "search.py")
    if not os.path.isfile(db):
        raise SystemExit(f"数据库文件不存在: {db}（可用 --db 或环境变量 EZRA_CONTENT_DB 指定）")
    if not os.path.isfile(search_py):
        raise SystemExit(f"统一检索脚本不存在: {search_py}（可用 --library-root 指定 LIB 根目录）")
    return lib_root, db, search_py


def run_search(argv_extra, db, lib_root, search_py, timeout=180):
    try:
        load_normalize(lib_root)
        from search import TOP_LEVEL_14 as expected_keys
    except ImportError as exc:
        raise RuntimeError(f"研究库依赖不完整，请核对 --library-root 与脚本依赖。{exc}") from exc
    cmd = [sys.executable, "-B", search_py] + argv_extra + [
        "--db", db, "--library-root", lib_root, "--format", "json",
    ]
    # 绝不追加 --log-search（保证 search_logs 与数据库零写入）
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run(cmd, cwd=tempfile.gettempdir(), capture_output=True, text=True, timeout=timeout, env=env)
    if p.returncode != 0:
        raise RuntimeError(f"search.py 返回非 0（exit={p.returncode}）：{(p.stderr or p.stdout)[-500:]}")
    data = json.loads(p.stdout)
    if not isinstance(data, dict) or set(data.keys()) != set(expected_keys):
        raise RuntimeError(f"search.py 顶层键不是精确 14 键：{sorted(data.keys()) if isinstance(data, dict) else type(data)}")
    return data


def main(argv=None):
    p = argparse.ArgumentParser(description="只读检索 Ezra-Content-Library（14 键 JSON），不写 search_logs、不改数据库。")
    p.add_argument("--db", default=None, help="SQLite 数据库路径（--db > EZRA_CONTENT_DB > 默认 LIB 路径）")
    p.add_argument("--library-root", default=None, help="LIB 根目录（含 scripts/search.py）")
    p.add_argument("--query", default=None, help="通用查询词")
    p.add_argument("--topic", action="append", default=[], help="按选题检索（可多次）")
    p.add_argument("--focus", action="append", default=[], help="同段必备概念组，组内以 | 分隔近义词，可重复传入")
    p.add_argument("--emotion", default=None, help="按情绪检索（逗号分隔）")
    p.add_argument("--category", default=None, help="按 12 大类别检索（支持简称）")
    p.add_argument("--min-score", type=float, default=None, help="最低质量分阈值（显式传入才过滤 quality_score）")
    p.add_argument("--limit", type=int, default=20, help="representative_works 最大条数（默认 20）")
    p.add_argument("--creator", default=None, help="按博主名或 creator_id")
    p.add_argument("--keyword", action="append", default=[], help="核心观点/关键词（可多次）")
    p.add_argument("--platform", action="append", default=[], help="平台过滤（platform_code 或中文名，可多次）")
    p.add_argument("--relationship", action="append", default=[], help="按人物关系检索")
    p.add_argument("--literature", action="append", default=[], help="按文学作品检索")
    p.add_argument("--narrative", action="append", default=[], help="按叙事结构/叙事方法检索")
    p.add_argument("--writing", action="append", default=[], help="按文案方法检索")
    p.add_argument("--visual", action="append", default=[], help="按视觉隐喻检索")
    p.add_argument("--audience", action="append", default=[], help="按受众反馈检索")
    p.add_argument("--brief", action="store_true", help="生成精简的选题 B 证据单，默认仅列候选")
    p.add_argument("--review", help="对照当前候选核验项目评阅 JSON，须与 --brief 同用")
    p.add_argument("--selftest", action="store_true", help="在 /tmp 对默认或指定真库执行两次只读检索并校验 14 键与 DB sha 不变")
    args = p.parse_args(argv)

    if args.review and not args.brief:
        p.error("--review 须与 --brief 同用")
    lib_root, db, search_py = resolve_paths(args)
    if args.selftest:
        nl = load_normalize(lib_root)
        sha0 = nl.sha256_file(db)
        mt0 = os.stat(db).st_mtime_ns
        r1 = run_search(["--topic", "人该如何面对失败？", "--limit", "20"], db, lib_root, search_py)
        r2 = run_search(["--topic", "父母的控制会怎样影响孩子？", "--emotion", "遗憾,不甘", "--min-score", "7", "--limit", "10"], db, lib_root, search_py)
        sha1 = nl.sha256_file(db)
        mt1 = os.stat(db).st_mtime_ns
        ok = (sha0 == sha1 and mt0 == mt1 and bool(r1["representative_works"])
              and all(w["quality_score"] is not None and w["quality_score"] >= 7 for w in r2["representative_works"])
              and all({w["work_id"] for w in r["representative_works"]} == {s["work_id"] for s in r["source_references"]} for r in (r1, r2)))
        res = {
            "selftest": "passed" if ok else "failed",
            "cwd_used_for_search": tempfile.gettempdir(),
            "db_path": db,
            "db_sha256_unchanged": sha0 == sha1,
            "query1_top_keys_count": len(r1.keys()),
            "query1_rep_works": len(r1["representative_works"]),
            "query1_source_refs": len(r1["source_references"]),
            "query2_multi_condition_rep_works": len(r2["representative_works"]),
            "query2_min_score_filter_honored": all((w.get("quality_score") is not None and w.get("quality_score") >= 7) for w in r2["representative_works"]),
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    extra = ["--limit", str(args.limit)]
    for flag, vals in (("--topic", args.topic), ("--focus", args.focus), ("--keyword", args.keyword), ("--platform", args.platform),
                       ("--relationship", args.relationship), ("--literature", args.literature),
                       ("--narrative", args.narrative), ("--writing", args.writing),
                       ("--visual", args.visual), ("--audience", args.audience)):
        for v in vals:
            extra.extend([flag, v])
    for flag, v in (("--query", args.query), ("--emotion", args.emotion), ("--category", args.category),
                    ("--creator", args.creator), ("--min-score", args.min_score)):
        if v is not None:
            extra.extend([flag, str(v)])
    try:
        data = run_search(extra, db, lib_root, search_py)
        if args.brief:
            from research_topic import brief
            data = brief(data, db, lib_root, args.review)
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as err:
        p.error(str(err))
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
