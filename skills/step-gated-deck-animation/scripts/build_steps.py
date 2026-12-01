#!/usr/bin/env python3
"""由“拆步规格 + 带 ▶ 的讲稿”生成 steps.override.json 和点击标注版讲稿，并校验 ▶ 数 = 步数。
用法: python build_steps.py spec.json says.txt out_dir [--top 1.6] [--bottom 6.38] [--slides slides.json]

spec.json 格式（页号为字符串）:
{
  "deck_version": "V43",
  "playback": {"default": "auto_slow", "dwell_ms": 200, "step_frames": 35, "rise_frames": 14},
  "canvas": [13.333, 7.5],
  "pages": {
    "1": {"title": "封面", "auto": true},
    "5": {"title": "四关", "steps": [
        {"label": "四张关卡", "regions": [[0,1.6,13.4,4.65]], "stagger": "left_to_right"},
        {"label": "分段条 + 出处", "regions": [[0,4.65,13.4,6.38]]}
    ]}
  }
}
底栏 / 回到主线会自动追加为最后一步（final），除非该页写 "no_final": true。
底栏在 says.txt 没有 ▶ 时，在该页写 "final_cue": "底栏那句收束话"，会补进标注版并告警。
says.txt 格式: "### 页号" 换行后是口播；在每一步对应的段落/句子前写 ▶。auto 页不写 ▶。
--slides 可选：用 extract_slides.py 的产出检查“版面页 vs spec 页”缺页/多页。
"""
import json, re, sys, os


def load_says(path):
    says = {}
    for b in open(path, encoding="utf8").read().split("### ")[1:]:
        i = b.index("\n"); says[int(b[:i].strip())] = b[i + 1:].strip()
    return says


def load_slide_pages(path):
    S = json.load(open(path, encoding="utf8"))
    pages = S.get("pages")
    if not isinstance(pages, dict):
        raise SystemExit("slides.json 缺少 pages 对象；请用本 skill 的 extract_slides.py 重新抽取")
    return set(pages)


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        raise SystemExit("usage: build_steps.py spec.json says.txt out_dir [--top 1.6] [--bottom 6.38] [--slides slides.json]")
    top = float(a[a.index("--top") + 1]) if "--top" in a else 1.6
    bottom = float(a[a.index("--bottom") + 1]) if "--bottom" in a else 6.38
    spec = json.load(open(a[0], encoding="utf8")); says = load_says(a[1]); out = a[2]
    W, H = spec.get("canvas", [13.333, 7.5])
    bad, warnings = [], []
    if "--slides" in a:
        deck_pages = load_slide_pages(a[a.index("--slides") + 1])
        spec_pages = set(spec.get("pages", {}))
        for pg in sorted(deck_pages - spec_pages, key=int):
            bad.append(f"P{pg}: 版面有页但 spec 未配置")
        for pg in sorted(spec_pages - deck_pages, key=int):
            bad.append(f"P{pg}: spec 有页但版面不存在")
    res = {"version": 1, "unit": "inch", "canvas": [W, H], "px_per_inch": spec.get("px_per_inch", 144)}
    if spec.get("deck_version"):
        res["deck_version"] = spec["deck_version"]
    if spec.get("playback"):
        res["playback"] = spec["playback"]
    res["rules"] = {
        "step0": f"眉标、标题以及中心点 y < {top} 的元素：进入页面自动出现，不计步骤",
        "final": f"中心点 y ≥ {bottom} 的元素（底栏 / 回到主线）：单独作为最后一步",
        "match": "其余元素按中心点落在哪个 region 归入对应步骤；按步骤顺序先匹配先得",
        "unmatched": "未匹配元素归入最近的步骤，并在 QA 报告中列出",
        "arrows": "箭头/连线归入它指向（右侧或下方）的元素所在步骤，并在该步内先于目标绘制；order=arrow_after 时随后",
        "image_caption": "图片与其下方图注同一步",
        "auto_pages": "auto 页：进入后按阅读顺序自动错开入场，不需要按键",
    }
    res["pages"] = {}
    md = ["# 讲稿 · 点击标注版\n"]
    if res.get("playback", {}).get("default") == "auto_slow":
        md.append("> 播放模式：自动慢速。进页自动出标题，之后约 1.4 秒一步；本页最后一步停住，翻页手动。按 A 可切回手动。\n")
    md.append("> 讲到【▶n】处按一下（→ / 空格 / 点击），出现该页第 n 步。标题进入页面自动出现；auto 页不需要按键。\n")
    auto = gated = clicks = 0
    for pg in sorted(spec["pages"], key=int):
        p = spec["pages"][pg]
        if int(pg) not in says:
            bad.append(f"P{pg}: says.txt 缺少 ### {pg}")
        s = says.get(int(pg), "")
        parts = s.split("▶")[1:]
        if p.get("auto"):
            if parts:
                bad.append(f"P{pg}: auto 页不应有 ▶（现有 {len(parts)}）")
            res["pages"][pg] = {"title": p.get("title", ""), "auto": True, "steps": []}
            md.append(f"## {pg}｜{p.get('title','')}（自动播放）\n\n{s or '（无口播）'}\n")
            auto += 1
            continue
        steps_in = p.get("steps") or []
        if not steps_in:
            bad.append(f"P{pg}: 非 auto 页没有 steps")
            continue
        steps = []
        for k, st in enumerate(steps_in, 1):
            d = {"step": k}; d.update(st); steps.append(d)
        if not p.get("no_final"):
            steps.append({"step": len(steps) + 1, "label": "底栏 / 回到主线",
                          "regions": [[0, bottom, W + 0.1, H]], "final": True})
        if p.get("final_cue") and len(parts) == len(steps) - 1:
            fc = str(p["final_cue"]).strip()
            parts.append(fc)
            s = s.rstrip() + "\n\n▶ " + fc
            warnings.append(f"P{pg}: 底栏无 ▶，用 final_cue 补了一句")
        if any(not part.strip() for part in parts):
            bad.append(f"P{pg}: 存在连续 ▶ 或空 cue")
        if len(parts) != len(steps):
            bad.append(f"P{pg}: ▶={len(parts)} 步数={len(steps)}")
        for st, part in zip(steps, parts):
            st["cue"] = re.split(r"[。？！，：；]", part.strip())[0][:24]
        # 区域重叠提示
        for i in range(len(steps)):
            for j in range(i + 1, len(steps)):
                for r1 in steps[i]["regions"]:
                    for r2 in steps[j]["regions"]:
                        ox = min(r1[2], r2[2]) - max(r1[0], r2[0]); oy = min(r1[3], r2[3]) - max(r1[1], r2[1])
                        if ox > 0.05 and oy > 0.05:
                            bad.append(f"P{pg}: 第{i+1}步与第{j+1}步 region 重叠（先匹配先得，确认是否有意）")
        clicks += len(steps)
        gated += 1
        res["pages"][pg] = {"title": p.get("title", ""), "auto": False, "steps": steps}
        n = [0]
        def rep(_): n[0] += 1; return f"**【▶{n[0]}】**"
        legend = "\n".join(f"- ▶{st['step']}：{st['label']}" for st in steps)
        md.append(f"## {pg}｜{p.get('title','')}（{len(steps)} 次按键）\n\n{legend}\n\n{re.sub('▶', rep, s)}\n")
    header_lines = 3 if res.get("playback", {}).get("default") == "auto_slow" else 2
    md.insert(header_lines, f"> 全场步内按键 {clicks} 次，另加翻页。\n")
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "steps.override.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "script_click_marked.md"), "w", encoding="utf8").write("\n".join(md))
    print(f"pages={len(spec['pages'])} auto={auto} gated={gated} clicks={clicks}")
    if warnings:
        print("WARNINGS:\n" + "\n".join(warnings))
    print("ISSUES:\n" + "\n".join(bad) if bad else "OK: ▶ 与步数全部一致，无重叠")


if __name__ == "__main__":
    main()
