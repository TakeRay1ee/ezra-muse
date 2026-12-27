#!/usr/bin/env python3
"""定时稿形式与引用检查（书籍解释视频链路第 9 步）。

用法: python3 check_copy.py narration.json [--anchor 位置]
输入 JSON: {"anchor": "位置", "duration": 255.18, "groups": [
  {"id": "g01", "start": 0.09, "end": 4.10, "lines": ["你以为，这本书写的是偷情。"],
   "function": "钩子", "source": "个人读法", "anchor": false, "chapter": "钩子"}]}
function 取值: 钩子/证据/转折/呼吸/收尾
source 取值: 原著明文/转述/个人读法/改编设想/读者样本（兼容旧标签导演增设）
ERROR 退出码 1，WARN 不阻断但须写入校验报告。
"""
import argparse, json, math, re, sys
from check_story import validate as validate_story

FUNCS = {"钩子", "证据", "转折", "呼吸", "收尾"}
SOURCES = {"原著明文", "转述", "个人读法", "改编设想", "导演增设", "读者样本"}
STAT = re.compile(r"(\d+|[一二三四五六七八九十]+)\s*(篇|成|%|％)")
DENOM = re.compile(r"(里|中|篇中|个里|分母|最高赞|样本)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--anchor", default=None)
    ap.add_argument("--story-contract", default=None, help="新工作流冻结前校验已独立评阅的故事契约")
    ap.add_argument("--myth", action="store_true", help="神话微恐怖，使用自由开场和系列用语")
    a = ap.parse_args()
    myth=a.myth
    with open(a.file,encoding="utf-8") as f: data=json.load(f)
    if not isinstance(data,dict):
        print("ERROR 文案须为对象"); return 1
    groups = data.get("groups", [])
    anchor = a.anchor or data.get("anchor", "")
    duration = data.get("duration")
    errors, warns = [], []
    if not groups:
        print("ERROR 无 groups"); return 1
    if not isinstance(groups,list) or not all(isinstance(g,dict) for g in groups):
        print("ERROR groups 必须是对象数组"); return 1
    if duration is None: duration=groups[-1].get("end")
    if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:
        print("ERROR 时长无效"); return 1
    aliases={"推进":"证据","反转":"转折","结算":"收尾"}
    for g in groups:
        if not isinstance(g.get("function"),str):
            print("ERROR function 缺失或非法"); return 1
        if myth:
            g["function"]=aliases.get(g.get("function"),g.get("function"))
            if str(g.get("source","")).startswith("原典"):
                g["source"]="原著明文"+g["source"][2:]
    if a.story_contract:
        try:
            with open(a.story_contract, encoding="utf-8") as f:
                contract = json.load(f)
            se, sw = validate_story(contract, data, require_reviewed=True)
        except (OSError, ValueError, TypeError) as exc:
            se, sw = [str(exc)], []
        errors.extend(se)
        warns.extend(sw)
    if myth and not 120 <= duration <= 180:
        warns.append("神话默认 2–3 分钟，核对指定片长与阅读时间")
    if not myth and not a.story_contract and not (180 <= duration <= 420):
        warns.append(f"总时长 {duration:.1f}s 不在 3–7 分钟（180–420s）")
    dashes = 0
    edge=0
    seen=set()
    for g in groups:
        gid = g.get("id", "?")
        lines = g.get("lines", [])
        if not isinstance(gid,str) or gid in seen or not gid.strip() or gid=="?":
            errors.append("文字组缺少或重复 id"); continue
        seen.add(gid)
        if not isinstance(lines,list) or not lines or not all(isinstance(l,str) and l.strip() and "\n" not in l and "\r" not in l for l in lines):
            errors.append(gid+" 空行或隐式换行"); continue
        start,end=g.get("start"),g.get("end")
        if not all(type(x) in (int,float) and math.isfinite(x) for x in (start,end)) or not 0<=start<end<=duration:
            errors.append(gid+" 时段非法或越界"); continue
        if start<edge-1e-6: errors.append(gid+" 时间重叠或乱序")
        edge=max(edge,end)
        text = "".join(lines)
        dashes += text.count("—") + text.count("–")
        if g.get("function") not in FUNCS:
            errors.append(f"{gid} function 缺失或非法: {g.get('function')!r}")
        src = str(g.get("source", ""))
        if not any(src.startswith(s) for s in SOURCES):
            errors.append(f"{gid} source 缺失或非法: {src!r}（无来源主张不得保留）")
        if len(lines) > 2:
            errors.append(f"{gid} 超过两行")
        for ln in lines:
            n = len(re.sub(r"[\[\]\s]", "", ln))
            if n > 18:
                errors.append(f"{gid} 单行 {n} 字 > 硬上限 18: {ln}")
            elif n > 16:
                warns.append(f"{gid} 单行 {n} 字 > 16: {ln}")
        dwell = g.get("end", 0) - g.get("start", 0)
        chars = len(re.sub(r"[\[\]\s，。：；、！？「」《》]", "", text))
        if dwell < 2.2-1e-6:
            errors.append(f"{gid} 停留 {dwell:.2f}s < 2.2s")
        if dwell and chars / dwell > 5.5+1e-6:
            errors.append(f"{gid} 阅读速度 {chars/dwell:.1f} 字/秒 > 5.5")
        if STAT.search(text) and not DENOM.search(text):
            warns.append(f"{gid} 统计句疑似无分母/口径: {text}")
    if dashes > 3:
        warns.append(f"破折号 {dashes} 处，复核停顿是否必要，保留锁定原句")
    # Recurrence, reversals and pauses are story decisions, never quotas.
    if anchor and not any(anchor in "".join(g.get("lines",[])) for g in groups if isinstance(g.get("lines"),list) and all(isinstance(x,str) for x in g["lines"])):
        warns.append("指定锚词未逐字出现，复核是否已用动作或物件承接")
    for g in groups:
        if isinstance(g.get("lines"),list) and all(isinstance(l,str) for l in g["lines"]):
            if re.search("命运的齿轮|真正可怕的是|谁又能想到|命运早已", "".join(g["lines"])):
                warns.append(str(g.get("id"))+" 复查抽象判断是否抢先说破证据，保留用户锁定原话")
    for w in warns: print("WARN ", w)
    for e in errors: print("ERROR", e)
    print(f"共 {len(groups)} 组 / {duration:.1f}s，ERROR {len(errors)}，WARN {len(warns)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
