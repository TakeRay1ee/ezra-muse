#!/usr/bin/env python3
"""Structural audit of a literary adaptation. Never claims to judge drama or factual truth.

python3 check_story.py story-contract.json [--narration narration.json] [--require-reviewed]
"""
import argparse
import json
from pathlib import Path

FUNCTIONS = {"冲突", "推进", "揭露", "高潮", "伏笔", "因果桥", "余波"}
KINDS = {"原著明文", "转述", "个人读法", "改编设想", "导演增设", "读者样本"}
FORMS = {"反常陈述", "价值两难", "结果倒置", "其他"}
VOICES = {"第三人称", "第一人称改编", "原著引语"}
VERDICTS = {"pending", "pass", "revise"}


def text_field(value):
    return isinstance(value, str) and value.strip().strip("。！. ").lower() not in {"","待填","待核","无","略","todo","n/a","待补","待定"}


def validate(data, narration=None, require_reviewed=False):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["契约必须是对象"], warnings

    def need(ok, msg):
        if not ok:
            errors.append(msg)

    def obj(value, label):
        if not isinstance(value, dict):
            errors.append(label + " 必须是对象")
            return {}
        return value

    def rows(value, label):
        if not isinstance(value, list):
            errors.append(label + " 必须是列表")
            return []
        return [obj(x, label + f"[{i}]") for i, x in enumerate(value)]

    def fields(row, label, *keys):
        for k in keys:
            need(text_field(row.get(k)), f"{label}.{k} 缺文字")

    def ids(items, label):
        found = {}
        for i, row in enumerate(items):
            key = row.get("id")
            if not text_field(key):
                errors.append(f"{label}[{i}].id 无效")
            elif key in found:
                errors.append(f"{label} 重复 id: {key}")
            else:
                found[key] = row
        return found

    def refs(value, available, label, *, nonempty=True):
        if not isinstance(value, list) or (nonempty and not value):
            errors.append(label + " 缺引用列表")
            return []
        result = []
        for key in value:
            if not isinstance(key, str) or key not in available:
                errors.append(f"{label} 悬空引用: {key!r}")
            else:
                result.append(key)
        need(len(result) == len(set(result)), label + " 有重复引用")
        return result

    need(type(data.get("version")) is int and data["version"] == 1, "不支持的契约 version")
    fields(data, "契约", "theme", "core_conflict", "duration_reason")
    people = ids(rows(data.get("characters"), "characters"), "characters")
    need(bool(people), "无人物清单")
    for key, character in people.items():
        fields(character, f"人物 {key}", "name", "identity", "boundary")
    sources = ids(rows(data.get("sources"), "sources"), "sources")
    need(bool(sources), "无原著来源")
    for key, source in sources.items():
        label = f"来源 {key}"
        fields(source, label, "locator", "evidence", "limits")
        need(source.get("kind") in KINDS if isinstance(source.get("kind"), str) else False,
             label + ".kind 非法")

    def primary(ref_ids):
        return any(sources[x].get("kind") in {"原著明文", "转述"} for x in ref_ids)

    hooks = rows(data.get("hooks"), "hooks")
    hook_map = ids(hooks, "hooks")
    need(bool(hooks), "缺开场候选")
    if len(hooks) == 1:
        need(text_field(data.get("single_hook_reason")), "仅一个开场须说明理由")
    for key, hook in hook_map.items():
        label = f"开场 {key}"
        fields(hook, label, "text", "expectation", "action", "cost")
        need(isinstance(hook.get("form"), str) and hook["form"] in FORMS,
             label + ".form 非法")
        voice = hook.get("voice")
        need(isinstance(voice, str) and voice in VOICES, label + ".voice 非法")
        speaker = hook.get("speaker_id")
        if voice in ("第一人称改编", "原著引语"):
            need(isinstance(speaker, str) and speaker in people, label + " 缺明确发声人物")
        if voice == "第一人称改编":
            need(hook.get("adaptation_label") is True, label + " 第一人称改编须明确标示")
        evidence = refs(hook.get("source_ids"), sources, label + ".source_ids")
        need(primary(evidence), label + " 无可追溯原著行动")
        if voice == "原著引语":
            need(any(sources[x].get("kind") == "原著明文" for x in evidence),
                 label + " 原话须有原著明文")
    selected = data.get("selected_hook")
    need(isinstance(selected, str) and selected in hook_map, "selected_hook 未关联候选开场")
    if len(hook_map) > 1 and len({x.get("form") for x in hook_map.values()
                                if isinstance(x.get("form"), str)}) == 1:
        warnings.append("开场候选同机制：比较真实冲突差异，不只改句式")

    beats = ids(rows(data.get("beats"), "beats"), "beats")
    need(bool(beats), "缺故事节拍")
    prior = set()
    for key, beat in beats.items():
        label = f"节拍 {key}"
        fields(beat, label, "before", "action", "after", "cost", "function_reason",
               "original_order", "audience_knows", "character_knows")
        refs(beat.get("character_ids"), people, label + ".character_ids")
        evidence = refs(beat.get("source_ids"), sources, label + ".source_ids")
        fun = beat.get("function")
        need(isinstance(fun, str) and fun in FUNCTIONS, label + ".function 非法")
        if fun in ("冲突", "推进", "揭露", "高潮"):
            need(primary(evidence), label + " 核心事件不得仅由读法或改编设想支撑")
            before, after = beat.get("before"), beat.get("after")
            if text_field(before) and text_field(after):
                need(before.strip() != after.strip(), label + " 前后状态完全相同")
        links = refs(beat.get("caused_by"), beats, label + ".caused_by", nonempty=False)
        need(set(links).issubset(prior), label + " 因果必须指向之前的展示节拍")
        if prior and not links and not text_field(beat.get("entry_reason")):
            errors.append(label + " 无前因或独立进入理由")
        prior.add(key)
    need(any(b.get("function") in ("冲突","推进","揭露","高潮") for b in beats.values()),
         "缺有原著依据的推进事件")
    if not any(b.get("function")=="高潮" for b in beats.values()):
        need(text_field(data.get("structure_reason")),"非高潮结构须说明代价或认识怎样累积")

    deleted = rows(data.get("deleted"), "deleted")
    if not deleted:
        need(text_field(data.get("no_deletion_reason")), "须记录删节或不删理由")
    for i, item in enumerate(deleted):
        fields(item, f"删节[{i}]", "event", "reason", "preserved_cause")
        refs(item.get("source_ids"), sources, f"删节[{i}].source_ids")

    ending = obj(data.get("ending"), "ending")
    fields(ending, "结尾", "text", "reframes", "responsibility_boundary")
    callback = ending.get("callback_beat")
    if callback is None:
        need(text_field(ending.get("open_reason")), "未回扣的结尾须说明留白或停在此处的理由")
    else:
        need(isinstance(callback, str) and callback in beats, "结尾缺有效前文回扣节拍")
    refs(ending.get("source_ids"), sources, "结尾.source_ids")
    counter = refs(ending.get("counterevidence_ids"), sources, "结尾.counterevidence_ids",
                   nonempty=False)
    if not counter:
        need(text_field(ending.get("counterevidence_gap")),
             "反证缺失须明确记缺口，不许伪造")
        warnings.append("反证缺口：独立审稿与用户裁决前不得把单边判断视作定论")

    review = obj(data.get("review"), "review")
    status = review.get("status")
    need(isinstance(status, str) and status in VERDICTS, "review.status 非法")
    if status == "pass":
        fields(review, "review", "reviewer", "writer", "blind_retelling",
               "source_audit", "ending_audit", "retained_hooks")
        if text_field(review.get("reviewer")) and text_field(review.get("writer")):
            need(review["reviewer"].strip() != review["writer"].strip(),
                 "独立评阅者不得等于执笔者")
        need(review.get("unresolved_blockers") == [], "通过审查仍存在阻断或未记录阻断状态")
        if not counter:
            need(text_field(review.get("counterevidence_gap_decision")), "缺反证时须记录独立审稿后用户裁决")
    elif require_reviewed:
        errors.append("未通过独立语义审稿，不得冻结文案")
    else:
        warnings.append("语义审稿未完成；仅结构通过不等于事实/戏剧性验收通过")

    if narration is not None:
        n = obj(narration, "narration")
        groups = rows(n.get("groups"), "narration.groups")
        need(bool(groups), "narration 缺文字组")
        covered = set()
        for g in groups:
            # 片名/作者独立组可不对应故事，但不能标为证据或转折逃避检查。
            if g.get("chapter") == "片名" and g.get("function") not in ("证据", "转折"):
                continue
            key = g.get("beat_id")
            if not isinstance(key, str) or key not in beats:
                errors.append(f"文字组 {g.get('id', '?')} 无有效 beat_id")
            else:
                covered.add(key)
                group_refs = refs(g.get("source_ids"), sources, f"文字组 {g.get('id', '?')}.source_ids")
                stated = g.get("source")
                if isinstance(stated, str) and stated.startswith(("原著明文", "转述")):
                    need(primary(group_refs), f"文字组 {g.get('id', '?')} 原著主张缺原著依据")
                    need(bool(set(group_refs) & {x for x in (beats[key].get("source_ids") or []) if isinstance(x, str)}),
                         f"文字组 {g.get('id', '?')} 原著引用未与节拍对应")
            voice = g.get("voice", "第三人称")
            need(isinstance(voice, str) and voice in VOICES, f"文字组 {g.get('id', '?')} voice 非法")
            if voice == "第一人称改编":
                speaker_id = g.get("speaker_id")
                need(isinstance(speaker_id, str) and speaker_id in people and g.get("adaptation_label") is True,
                     f"文字组 {g.get('id', '?')} 第一人称必须标人物与改编身份")
        for key, beat in beats.items():
            if key not in covered and beat.get("function") in ("冲突", "推进", "揭露", "高潮"):
                # 无文字、只靠动作传达时必须明确声明。
                need(text_field(beat.get("visual_only_reason")),
                     f"核心节拍 {key} 未在文字中映射，也未声明只由动作承担")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("--narration", type=Path)
    parser.add_argument("--require-reviewed", action="store_true")
    args = parser.parse_args()
    try:
        data = json.loads(args.contract.read_text(encoding="utf-8"))
        narration = json.loads(args.narration.read_text(encoding="utf-8")) if args.narration else None
        errors, warnings = validate(data, narration, args.require_reviewed)
    except (OSError, ValueError, TypeError) as exc:
        errors, warnings = [str(exc)], []
    for warn in warnings:
        print("WARN ", warn)
    for error in errors:
        print("ERROR", error)
    print(f"结构检查 ERROR {len(errors)}，WARN {len(warnings)}；不证明事实或戏剧性。")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
