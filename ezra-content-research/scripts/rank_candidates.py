"""将研究助手按原问给出的顺序绑定到一份未评阅的真实候选快照。"""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

from query_library import resolve_paths


def rerank(pool, topic, positions, db):
    if not isinstance(pool, dict) or not topic or pool.get("题目") != topic:
        raise ValueError("候选与原问不一致")
    if any(pool.get(k) for k in ("支持", "反证", "启发", "排除", "重排")):
        raise ValueError("只能对初始候选重排，不能读取评阅结果或反复重排")
    works = pool.get("候选")
    if not isinstance(works, list) or not all(isinstance(r, dict) for r in works):
        raise ValueError("缺少候选")
    if len(positions) > 10 or len(set(positions)) != len(positions):
        raise ValueError("最多十个不同位置")
    if any(type(i) is not int or not 1 <= i <= len(works) for i in positions):
        raise ValueError("位置必须是本次列表中的正整数")
    signed = json.dumps([topic, works], ensure_ascii=False, sort_keys=True).encode()
    out = {"题目": topic, "初排条数": len(works), "初排指纹": hashlib.sha256(signed).hexdigest(),
           "重排": [], "缺位": 10-len(positions), "状态": "候选，使用前仍须核查来源与论据。"}
    con = sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro", uri=True)
    try:
        urls = set()
        for pos in positions:
            work = works[pos-1]
            row = con.execute("""SELECT w.title,w.original_url,w.full_text,s.digest_text,w.analysis_depth
                 FROM works w LEFT JOIN subtitle_digests s USING(work_id) WHERE w.work_id=?""",
                              (work.get("work_id"),)).fetchone()
            if not row or not row[1] or (row[0],row[1]) != (work.get("题名"),work.get("链接")) or row[1] in urls:
                raise ValueError("来源错位或作品重复")
            text = {"works.full_text":row[2], "subtitle_digests":row[3]}.get(work.get("命中位置"))
            part = work.get("待核片段")
            if not text or not isinstance(part,str) or not part.strip() or part not in text or row[4] in ("metadata_only","summary_only"):
                raise ValueError("缺少可定位的正文或字幕归纳。标题和索引请单列为线索")
            urls.add(row[1])
            out["重排"].append({"初排位置": pos, **work})
    finally:
        con.close()
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pool",type=Path,help="query_library.py --brief 的未评阅结果")
    p.add_argument("--topic",required=True)
    p.add_argument("--order",nargs="*",type=int,required=True,help="按优先级给出原位置，1 起算。可留空")
    p.add_argument("--db")
    p.add_argument("--library-root")
    args=p.parse_args()
    try:
        _,db,_=resolve_paths(args)
        data=rerank(json.loads(args.pool.read_text()),args.topic,args.order,db)
        print(json.dumps(data,ensure_ascii=False,indent=2))
    except (ValueError,OSError,sqlite3.Error) as error:
        p.error(str(error))


if __name__=="__main__":
    main()
