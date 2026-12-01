#!/usr/bin/env python3
"""用 slides.json（extract_slides.py 产出）校验 steps.override.json：
每个元素恰好归入一步；报告未匹配元素、空步骤、重复 id、缺页/多页，并输出 assignment.json 与 coverage_summary.json。
用法: python check_coverage.py slides.json steps.override.json [out_dir]
规则与 steps.override.json 的 rules 一致：
  中心 y < top -> step 0；中心 y >= bottom -> final；其余按 region 先匹配先得；未匹配 -> 最近步骤（记为 unmatched）。
  箭头(kind=arrow) 归入其右侧/下方最近元素的步骤。
"""
import json, sys, os, re


def center(b): return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
def inside(c, r): return r[0] <= c[0] <= r[2] and r[1] <= c[1] <= r[3]
def dist(c, r):
    dx = max(r[0] - c[0], 0, c[0] - r[2]); dy = max(r[1] - c[1], 0, c[1] - r[3]); return (dx * dx + dy * dy) ** .5


def main(sl, st, out="."):
    S = json.load(open(sl, encoding="utf8")); P = json.load(open(st, encoding="utf8"))
    if not isinstance(S.get("pages"), dict):
        raise SystemExit("slides.json 缺少 pages 对象；请用本 skill 的 extract_slides.py 重新抽取")
    deck_pages = set(S["pages"]); conf_pages = set(P.get("pages", {}))
    rules = P.get("rules", {})
    m = re.search(r"y < ([\d.]+)", rules.get("step0", ""))
    top = float(m.group(1)) if m else 1.6
    m = re.search(r"y ≥ ([\d.]+)", rules.get("final", ""))
    bottom = float(m.group(1)) if m else 6.38
    issues, report, assign = [], [], {}
    stats = {"deck_pages": len(deck_pages), "config_pages": len(conf_pages), "auto_pages": 0,
             "gated_pages": 0, "steps": 0, "elements": 0, "empty_steps": 0,
             "unmatched": 0, "duplicate_ids": 0, "issues": 0}

    for pg in sorted(deck_pages - conf_pages, key=int):
        issues.append(f"P{pg}: 版面有页但配置缺失")
    for pg in sorted(conf_pages - deck_pages, key=int):
        issues.append(f"P{pg}: 配置有页但版面不存在")

    for pg in sorted(conf_pages, key=int):
        els = S["pages"].get(pg, [])
        conf = P["pages"][pg]
        stats["elements"] += len(els)
        ids = [e.get("id") for e in els]
        dup = sorted({x for x in ids if ids.count(x) > 1})
        if dup:
            stats["duplicate_ids"] += len(dup)
            issues.append(f"P{pg}: 重复 id {dup}")
        if conf.get("auto"):
            stats["auto_pages"] += 1
            if conf.get("steps"):
                issues.append(f"P{pg}: auto 页不应有 steps")
            assign[pg] = {"auto": True}
            report.append(f"P{pg} {conf.get('title','')}: auto ({len(els)} elements)")
            continue
        steps = conf.get("steps") or []
        if not steps:
            issues.append(f"P{pg}: 非 auto 页没有 steps")
            assign[pg] = {"auto": False, "assignment": {}}
            report.append(f"P{pg} {conf.get('title','')}: ⚠无 steps")
            continue
        stats["gated_pages"] += 1
        stats["steps"] += len(steps)
        for k, s in enumerate(steps, 1):
            if s.get("step") != k:
                issues.append(f"P{pg}: 步骤编号不连续（第{k}个是 {s.get('step')}）")
            if not s.get("regions"):
                issues.append(f"P{pg}: 第{k}步没有 regions")
        finals = [s.get("step") for s in steps if s.get("final")]
        if len(finals) > 1:
            issues.append(f"P{pg}: 多个 final 步 {finals}")
        if not finals:
            issues.append(f"P{pg}: 缺少 final 步")
        elif finals[0] != len(steps):
            issues.append(f"P{pg}: final 步不在最后（{finals[0]}/{len(steps)}）")
        final = finals[-1] if finals else None

        a, unmatched, arrows = {}, [], []
        for e in els:
            c = center(e["bbox"])
            if c[1] < top:
                a[e["id"]] = 0; continue
            if final is not None and c[1] >= bottom:
                a[e["id"]] = final; continue
            if e.get("kind") == "arrow":
                arrows.append(e); continue
            hit = next((s["step"] for s in steps if not s.get("final") and any(inside(c, r) for r in s.get("regions", []))), None)
            if hit is None:
                candidates = [s for s in steps if not s.get("final") and s.get("regions")]
                if candidates:
                    hit = min(candidates, key=lambda s: min(dist(c, r) for r in s["regions"]))["step"]
                    unmatched.append(e["id"] + (f"「{e['text'][:12]}」" if e.get("text") else ""))
                else:
                    hit = 1
            a[e["id"]] = hit

        def ov(a0, a1, b0, b1): return min(a1, b1) - max(a0, b0)
        for e in arrows:  # 水平箭头跟随右侧且纵向重叠的目标；竖直箭头跟随下方且横向重叠的目标
            eb = e["bbox"]; ac = center(eb); horiz = (eb[2] - eb[0]) >= (eb[3] - eb[1])
            best, bd = None, 1e9
            for o in els:
                if o is e or o.get("kind") == "arrow" or a.get(o["id"], 0) == 0: continue
                ob = o["bbox"]; oc = center(ob)
                if horiz:
                    if oc[0] < ac[0] - 0.05 or ov(eb[1], eb[3], ob[1], ob[3]) <= 0: continue
                    d = oc[0] - ac[0]
                else:
                    if oc[1] < ac[1] - 0.05 or ov(eb[0], eb[2], ob[0], ob[2]) <= 0: continue
                    d = oc[1] - ac[1]
                if d < bd: best, bd = o, d
            if best is None:  # 兜底：无重叠目标时退回“右侧/下方最近”
                for o in els:
                    if o is e or o.get("kind") == "arrow" or a.get(o["id"], 0) == 0: continue
                    oc = center(o["bbox"])
                    if oc[0] >= ac[0] - 0.05 or oc[1] >= ac[1] - 0.05:
                        d = ((oc[0] - ac[0]) ** 2 + (oc[1] - ac[1]) ** 2) ** .5
                        if d < bd: best, bd = o, d
            a[e["id"]] = a[best["id"]] if best else 1

        counts = {s["step"]: [k for k, v in a.items() if v == s["step"]] for s in steps}
        empty = [s["step"] for s in steps if not counts[s["step"]]]
        if empty:
            stats["empty_steps"] += len(empty)
            issues.append(f"P{pg}: 空步骤 {empty}")
        if unmatched:
            stats["unmatched"] += len(unmatched)
            issues.append(f"P{pg}: 未匹配 {unmatched}")
        assign[pg] = {"auto": False, "assignment": a}
        line = f"P{pg} {conf.get('title','')}: " + " | ".join(f"{k}:{len(v)}" for k, v in counts.items())
        if empty: line += f"  ⚠空步骤 {empty}"
        if unmatched: line += f"  ⚠未匹配 {unmatched}"
        report.append(line)

    stats["issues"] = len(issues)
    os.makedirs(out, exist_ok=True)
    json.dump(assign, open(os.path.join(out, "assignment.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    json.dump(stats, open(os.path.join(out, "coverage_summary.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "coverage_report.txt"), "w", encoding="utf8").write("\n".join(report))
    print("\n".join(report))
    print(f"\npages: deck={stats['deck_pages']} config={stats['config_pages']} "
          f"auto={stats['auto_pages']} gated={stats['gated_pages']} steps={stats['steps']} "
          f"elements={stats['elements']} empty={stats['empty_steps']} unmatched={stats['unmatched']} "
          f"duplicate_ids={stats['duplicate_ids']}")
    print(f"issues={stats['issues']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
