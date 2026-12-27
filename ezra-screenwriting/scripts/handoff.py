"""Validate the exchange document, optionally comparing its locked text to a render timeline."""
import argparse
import hashlib
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and value.strip().lower() not in ('','待填','待确认','无','todo','pending')


def unique(rows,label):
    require(isinstance(rows,list) and rows, '缺少'+label)
    result={}
    for row in rows:
        require(isinstance(row,dict) and text(row.get('id')) and row['id'] not in result,label+' 缺 ID 或重复')
        result[row['id']]=row
    return result


def fingerprint(doc):
    content={k:v for k,v in doc.items() if k!='approval'}
    return hashlib.sha256(json.dumps(content,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def validate(doc,confirmed=False,timeline=None):
    require(isinstance(doc,dict) and doc.get('schema')=='ezra-handoff-1','交接格式不符')
    require(all(text(doc.get(k)) for k in ('project_id','version','title')),'缺项目、版本或标题')
    require(doc.get('series') in ('book','myth'),'系列只能为 book 或 myth')
    book=doc['series']=='book'
    if book:
        require(text(doc.get('author')),'书籍缺作者')
    groups=unique(doc.get('groups'),'原稿组')
    for key,g in groups.items():
        lines=g.get('lines')
        require(isinstance(lines,list) and 1<=len(lines)<=2 and all(text(v) and len(v)<=18 and '\n' not in v and '\r' not in v for v in lines),key+' 行数、字数或文本无效')
    require(('focus' in groups)==book and (not book or len(groups['focus']['lines'])==1),'书籍需要单行 focus，神话不使用书籍标题区')
    scenes=unique(doc.get('scenes'),'分场')
    for key,row in scenes.items():
        require(text(row.get('setting')) and text(row.get('event')),key+' 缺场景或事件')
    shots=unique(doc.get('shots'),'文字分镜')
    seen=[]
    for k,row in shots.items():
        require(row.get('scene') in scenes and all(text(row.get(n)) for n in ('action','discovery','caption_cue','cut_reason')), k+' 缺分场引用、动作、发现、出字或切点')
        ids=row.get('groups')
        require(isinstance(ids,list) and all(isinstance(i,str) and i in groups for i in ids) and len(ids)==len(set(ids)),k+' 原稿引用错误或单镜组号重复')
        for i in ids:
            if not seen or i!=seen[-1]:
                seen.append(i)
    require(seen==list(groups),'原稿组遗漏、重复或顺序改变')
    require(list(dict.fromkeys(q['scene'] for q in shots.values()))==list(scenes),'场次遗漏或首次出场乱序')
    h=fingerprint(doc)
    if confirmed or timeline is not None:
        a=doc.get('approval',{})
        require(a.get('status')=='confirmed' and a.get('sha256')==h and text(a.get('source')),'未确认、无确认依据或冻结版本发生变化')
    if timeline is not None:
        o=timeline.get('opening')
        require(bool(o)==book,'系列与题名区冲突')
        if book:
            require([o.get(k) for k in ('title','author')]==[doc['title'],doc['author']],'题名或作者被改')
        rows=[]
        for row in timeline['lines']:
            lines=[row['text']]
            if row.get('second'):lines.append(row['second']['text'])
            rows.append((row['frames'][0],row['id'],lines))
        if book:rows.append((5*timeline['fps'],'focus',[o['focus']]))
        require([(k,l) for _,k,l in sorted(rows)]==[(k,g['lines']) for k,g in groups.items()],'成片字幕有遗漏、改字、乱序或重新断行')
        require([x['id'] for x in timeline['shots']]==list(shots),'成片镜号或顺序与分镜不一致')
    return h


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('handoff',type=Path)
    p.add_argument('--confirmed',action='store_true')
    p.add_argument('--timeline',type=Path)
    a=p.parse_args()
    try:
        h=validate(json.loads(a.handoff.read_text(encoding='utf-8')),a.confirmed,json.loads(a.timeline.read_text(encoding='utf-8')) if a.timeline else None)
        print('内容摘要',h)
        print('已核对冻结版本，仍须查实际确认来源和制作授权' if a.confirmed or a.timeline else '仅结构通过，不代表确认')
    except (ValueError,KeyError,TypeError,AttributeError,OSError,IndexError) as exc:
        p.exit(1,'BLOCKED '+str(exc)+'\n')
