// 示例：演示每种页型的写法。复制本文件改内容即可。
// 运行：NODE_PATH=<你的 node_modules 路径> node example_deck.js <输出目录>
const path = require("path");
const { createDeck } = require("./deck_lib.js");
const OUT = process.argv[2] || ".";
const D = createDeck({ title: "示例：外部模型怎么用", author: "", saysFile: path.join(__dirname, "example_says.txt"), imgDir: OUT });
const { C, X0, W, XR, mix, mixc, T, slide, eyebrow, title, callout, frame, card, bar, H, flow, arrow, ph, numdot, divider, level, notes, pres } = D;
const { INK, TEAL, GOLD, RED, LIGHT, TINT } = C;
const RAIL = ["壹 · 看见 · 看懂", "贰 · 用上", "叁 · 留下"];

// 1 封面：居中大标题 + 副标题 + 一行框架预告
{ const s = slide(LIGHT); s._title = "封面";
  T(s, "外部模型，如何真正为我们所用？", { x: 0.8, y: 2.15, w: 11.7, h: 1.3, fontSize: 46, bold: true, align: "center", valign: "middle" });
  T(s, "从外部能力，到内部研发资产", { x: 0.8, y: 3.5, w: 11.7, h: 0.6, fontSize: 22, align: "center", color: mix(.7) });
  T(s, "看见 · 看懂　　—　　用上　　—　　留下", { x: 0.8, y: 4.25, w: 11.7, h: 0.45, fontSize: 15, align: "center", color: mix(.55) });
  notes(s); }

// 2 数字卡 + 柱状图
{ const s = slide(TINT); eyebrow(s, "外部在发生什么"); title(s, "外部模型这几年换代越来越快");
  [["120 万", "公开模型", "示意值，非精确统计", INK], ["90 万", "AI 相关项目", "示意值，占位演示", TEAL], ["3 万", "一年 AI 论文", "示意值，占位演示", GOLD]].forEach((a, i) => {
    const y = 1.85 + i * 1.42; card(s, X0, y, 5.3, 1.25, a[3], { left: true });
    T(s, a[0], { x: X0 + 0.3, y, w: 2.0, h: 1.25, fontSize: 30, bold: true, color: a[3], valign: "middle", fit: "shrink" });
    T(s, [{ text: a[1] + "\n", options: { bold: true, fontSize: 14 } }, { text: a[2], options: { fontSize: 11.5, color: mix(.6, TINT) } }], { x: X0 + 2.4, y, w: 2.8, h: 1.25, valign: "middle" }); });
  s.addChart(pres.charts.BAR, [{ name: "v", labels: ["2022", "2023", "2024", "2025", "2026"], values: [5, 12, 28, 60, 120] }], { x: 6.4, y: 1.8, w: 6.2, h: 4.2, barDir: "col", chartColors: [INK], showValue: true, dataLabelFontFace: D.FONT, catAxisLabelFontFace: D.FONT, valAxisHidden: true, valGridLine: { style: "none" } });
  callout(s, "外面出得越来越快；光多没用，关键看它到底能干嘛。"); notes(s, "数字均为示意占位，上台前按真实来源替换。"); }

// 3 四关框架页（全场骨架，结尾要原样回收）
{ const s = slide(LIGHT); eyebrow(s, "我们的方法"); title(s, "把外部技术变成自己的本事，要过四关");
  [["看见", "知道外面出了啥", 0], ["看懂", "摸清对我们有没有用", 0], ["用上", "放进业务里跑起来", 1], ["留下", "攒下下次能直接用的", 1]].forEach((a, i) => {
    const x = X0 + i * 3.03, w = 2.75; card(s, x, 1.95, w, 2.6, a[2] ? TEAL : mix(.25), { fill: a[2] ? mixc(TEAL, .08) : mix(.03) });
    T(s, "第 " + (i + 1) + " 关", { x: x + 0.25, y: 2.12, w: w - 0.5, h: 0.3, fontSize: 11, color: mix(.45) });
    T(s, a[0], { x: x + 0.25, y: 2.5, w: w - 0.5, h: 0.95, fontSize: 38, bold: true, color: a[2] ? TEAL : INK });
    T(s, a[1], { x: x + 0.25, y: 3.5, w: w - 0.5, h: 0.8, fontSize: 14, color: mix(.7) });
    if (i < 3) arrow(s, x + w - 0.02, 3.0, 0.3, 0.5); });
  callout(s, "光看过还不够，真用上、留下来才算数。"); notes(s); }

divider(0, "一", "看见 · 看懂", "外部有什么，我们要什么；值不值得投入，先跑一次基线", RAIL);

// 5 案例页：流程 + 素材占位 + 回到主线
{ const s = slide(LIGHT); eyebrow(s, "看懂 · 叫停的例子"); title(s, "先跑基线再动手：试过了，走不通就停");
  ["需求收集", "初筛", "基线验证", "投入决策"].forEach((t, i) => { const x = X0 + i * 3.03; flow(s, x, 1.9, 2.7, 0.7, [{ text: t, options: { bold: true, fontSize: 15 } }], i == 2, i == 2 ? mixc(GOLD, .14) : null); if (i < 3) arrow(s, x + 2.72, 2.05, 0.3, 0.4); });
  ph(s, X0, 2.9, 5.8, 3.3, "待贴示意图（演示用）");
  bar(s, X0 + 6.07, 2.9, 5.8, 1.0, INK, H("想做什么", "把重复操作交给脚本", INK, 14));
  bar(s, X0 + 6.07, 4.05, 5.8, 1.0, RED, H("结果", "产出达不到要求", RED, 14));
  bar(s, X0 + 6.07, 5.2, 5.8, 1.0, GOLD, H("结论", "走不通，及时停手", GOLD, 14));
  frame(s, "看懂，不是证明模型多牛，而是先摸清它在我们这儿管不管用。"); notes(s); }

// 6 三级换场页
const LV = [["拿来用", "有人兜底 · 补得最少", INK, "用上 · 第一级"], ["组合用", "兜底变薄 · 补流程和复核", TEAL, "用上 · 第二级"], ["教会它", "兜底很薄 · 补规则、数据、诊断", GOLD, "用上 · 第三级"]];
level(1, LV, "例子 A · 例子 B", "兜底厚 · 自己补得少", "兜底薄 · 自己补得多");

// 7 结尾：主句 + 四关回收（不加新框架、不放联系人）
{ const s = slide(LIGHT); s._title = "结尾";
  T(s, "外部模型只是起点。", { x: 0.8, y: 1.65, w: 11.7, h: 1.0, fontSize: 42, bold: true, align: "center" });
  [["看见", 0], ["看懂", 0], ["用上", 1], ["留下", 1]].forEach((a, i) => { const x = X0 + i * 3.03, w = 2.75; card(s, x, 3.75, w, 1.85, a[1] ? TEAL : INK, { fill: a[1] ? mixc(TEAL, .08) : mix(.04) });
    T(s, a[0], { x: x + 0.25, y: 3.95, w: w - 0.5, h: 0.75, fontSize: 30, bold: true, color: a[1] ? TEAL : INK }); if (i < 3) arrow(s, x + w - 0.02, 4.25, 0.3, 0.4); });
  T(s, "谢谢 · Q&A", { x: 0.8, y: 6.4, w: 11.7, h: 0.4, fontSize: 14, align: "center", color: mix(.45) });
  notes(s); }

D.save(path.join(OUT, "example_deck.pptx"), path.join(OUT, "example_script.md")).then(() => console.log("done"));
