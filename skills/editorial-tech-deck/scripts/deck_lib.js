// editorial-tech-deck 组件库（pptxgenjs）。用法见 SKILL.md 与 scripts/example_deck.js。
// 运行：NODE_PATH=<你的 node_modules 路径> node your_deck.js
const P = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

const C = { INK: "0A1F3D", TEAL: "1A6A8A", GOLD: "8A6A00", RED: "B5473A", LIGHT: "F5F6F8", TINT: "EDF0F4", ACCENT: "F2B544" };
const FONT = "Microsoft YaHei"; // 只用微软雅黑：Win/Mac Office 自带，避免方框乱码
const X0 = 0.73, W = 11.87, XR = X0 + W; // 16:9 宽版 13.333 x 7.5 英寸的内容区

const hex = n => n.toString(16).padStart(2, "0");
const rgb = c => [0, 2, 4].map(i => parseInt(c.substr(i, 2), 16));
function mixc(c, a, bg) { const A = rgb(c), B = rgb(bg || C.LIGHT); return A.map((v, i) => hex(Math.round(a * v + (1 - a) * B[i]))).join("").toUpperCase(); }
const mix = (a, bg) => mixc(C.INK, a, bg); // 墨色按透明度混到背景：mix(.5) = 次要文字灰

function createDeck(opts) {
  opts = opts || {};
  const pres = new P(); pres.layout = "LAYOUT_WIDE";
  pres.title = opts.title || ""; pres.author = opts.author || ""; pres.subject = opts.subject || "";
  pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
  const SAY = {};
  if (opts.saysFile && fs.existsSync(opts.saysFile)) {
    fs.readFileSync(opts.saysFile, "utf8").split(/^### /m).filter(Boolean).forEach(b => { const i = b.indexOf("\n"); SAY[+b.slice(0, i)] = b.slice(i + 1).trim(); });
  }
  const IMS = {}; // 图片尺寸缓存，用于等比放置
  const imgDir = opts.imgDir || ".";
  let PG = 0, PH = 0; const LOG = [];

  const D = { pres, C, FONT, X0, W, XR, mix, mixc, LOG };
  D.T = (s, t, o) => s.addText(t, Object.assign({ fontFace: FONT, margin: 0, color: C.INK }, o));
  D.slide = bg => { PG++; const s = pres.addSlide(); s.background = { color: bg }; s._bg = bg; s._pg = PG; s._scr = []; return s; };
  D.eyebrow = (s, t) => D.T(s, t, { x: X0, y: 0.38, w: W, h: 0.3, fontSize: 11, color: mix(.55, s._bg), charSpacing: 3 });
  D.title = (s, t, size) => { s._title = t; D.T(s, t, { x: X0, y: 0.72, w: W, h: 0.85, fontSize: size || (t.length > 28 ? 25 : 29), bold: true, valign: "middle", fit: "shrink" }); };
  D.callout = (s, t, y) => { s._scr.push("底栏：" + t); y = y || 6.42;
    s.addShape(pres.shapes.RECTANGLE, { x: X0, y, w: W, h: 0.66, fill: { color: mix(.045, s._bg) }, line: { type: "none" } });
    s.addShape(pres.shapes.RECTANGLE, { x: X0, y, w: 0.04, h: 0.66, fill: { color: C.INK }, line: { type: "none" } });
    D.T(s, t, { x: X0 + 0.3, y, w: W - 0.45, h: 0.66, fontSize: 16, valign: "middle", fit: "shrink" }); };
  // 案例页底部的深色“回到主线”条：一句话说明这个例子服务于哪个框架
  D.frame = (s, t, y) => { s._scr.push("回到主线：" + t); y = y || 6.42;
    s.addShape(pres.shapes.RECTANGLE, { x: X0, y, w: W, h: 0.66, fill: { color: C.INK }, line: { type: "none" } });
    D.T(s, "回到主线", { x: X0 + 0.25, y, w: 1.7, h: 0.66, fontSize: 11, bold: true, color: C.ACCENT, valign: "middle", charSpacing: 2 });
    D.T(s, t, { x: X0 + 1.95, y, w: W - 2.1, h: 0.66, fontSize: 15, color: "FFFFFF", valign: "middle", fit: "shrink" }); };
  D.card = (s, x, y, w, h, accent, o) => { o = o || {};
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: o.fill || mix(.03, s._bg) }, line: { type: "none" } });
    if (o.left) s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.045, h, fill: { color: accent }, line: { type: "none" } });
    else s.addShape(pres.shapes.RECTANGLE, { x, y, w, h: 0.035, fill: { color: accent }, line: { type: "none" } }); };
  D.bar = (s, x, y, w, h, accent, runs, fs) => {
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: mix(.03, s._bg) }, line: { type: "none" } });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.035, h, fill: { color: accent }, line: { type: "none" } });
    D.T(s, runs, { x: x + 0.22, y, w: w - 0.32, h, fontSize: fs || 13, color: mix(.85, s._bg), valign: "middle", fit: "shrink" }); };
  D.H = (a, b, c, fs) => [{ text: a + "\n", options: { bold: true, fontSize: fs || 13.5, color: c || C.INK } }, { text: b, options: { fontSize: (fs || 13.5) - 1.5 } }];
  D.flow = (s, x, y, w, h, runs, strong, tint) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06, fill: { color: tint || mix(strong ? .09 : .055, s._bg) }, line: { type: "none" } });
    D.T(s, runs, { x: x + 0.06, y, w: w - 0.12, h, fontSize: 12, align: "center", valign: "middle", color: mix(.85, s._bg), fit: "shrink" }); };
  // 箭头一律用形状画，不用 → 字符（部分字体缺字）
  D.arrow = (s, x, y, w, h, down) => { w = w || 0.3; h = h || 0.4; const c = mix(.35, s._bg);
    if (down) s.addShape(pres.shapes.DOWN_ARROW, { x: x + w / 2 - 0.08, y: y + 0.02, w: 0.16, h: Math.max(0.16, h - 0.04), fill: { color: c }, line: { type: "none" } });
    else s.addShape(pres.shapes.RIGHT_ARROW, { x: x + w / 2 - 0.11, y: y + h / 2 - 0.07, w: 0.22, h: 0.14, fill: { color: c }, line: { type: "none" } }); };
  D.numdot = (s, x, y, n, c) => { s.addShape(pres.shapes.OVAL, { x, y, w: 0.4, h: 0.4, fill: { color: c }, line: { type: "none" } });
    D.T(s, String(n), { x, y, w: 0.4, h: 0.4, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle" }); };
  // 素材占位：虚线框 + 标签 + 说明。视频/GIF 一律用占位，由用户本地插入
  D.ph = (s, x, y, w, h, desc, tag) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: mix(.02, s._bg) }, line: { color: mix(.25, s._bg), width: 1, dashType: "dash" }, objectName: "pic_ph-" + (++PH) });
    const ty = y + h / 2 - 0.32;
    D.T(s, tag || "待贴素材", { x: x + w / 2 - 0.7, y: ty, w: 1.4, h: 0.26, fontSize: 9, align: "center", valign: "middle", color: mix(.45, s._bg), charSpacing: 2, line: { color: mix(.3, s._bg), width: 0.75 } });
    D.T(s, desc, { x: x + 0.08, y: ty + 0.34, w: w - 0.16, h: Math.min(0.7, h - 0.4), fontSize: 10.5, align: "center", valign: "top", color: mix(.5, s._bg), fit: "shrink" }); };
  // 图片：白底细框内等比居中，可选斜体图注
  D.img = (s, name, x, y, w, h, cap, bg) => {
    const file = path.join(imgDir, name);
    if (!IMS[name]) { const sz = require("child_process").execSync(`python3 -c "from PIL import Image;i=Image.open('${file.replace(/'/g, "\\'")}');print(i.size[0],i.size[1])"`).toString().trim().split(" ").map(Number); IMS[name] = sz; }
    const [pw, ph] = IMS[name]; const capH = cap ? 0.3 : 0; const bh = h - capH;
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h: bh, fill: { color: bg || "FFFFFF" }, line: { color: mix(.12, s._bg), width: 0.75 } });
    let iw = w - 0.06, ih = iw * ph / pw; if (ih > bh - 0.06) { ih = bh - 0.06; iw = ih * pw / ph; }
    s.addImage({ path: file, x: x + (w - iw) / 2, y: y + (bh - ih) / 2, w: iw, h: ih });
    if (cap) D.T(s, cap, { x, y: y + bh + 0.03, w, h: capH - 0.03, fontSize: 10, italic: true, color: mix(.5, s._bg), fit: "shrink" }); };
  D.rail = (s, y, labels, active) => { const n = labels.length, g = 0.18, cw = (W - (n - 1) * g) / n;
    labels.forEach((l, i) => { const cx = X0 + i * (cw + g), on = i === active;
      s.addShape(pres.shapes.RECTANGLE, { x: cx, y, w: cw, h: on ? 0.028 : 0.02, fill: { color: on ? C.INK : mix(.14, s._bg) }, line: { type: "none" } });
      D.T(s, l, { x: cx, y: y + 0.09, w: cw, h: 0.28, fontSize: 10.5, bold: on, charSpacing: 2, color: on ? C.INK : mix(.35, s._bg) }); }); };
  // 讲稿进备注；todo 是“待补/备答/口径”，只进备注、不上屏
  D.notes = (s, todo) => { const say = SAY[s._pg] || "（分幕页，停顿即可。）";
    s.addNotes(say + (todo ? "\n\n——\n【待补 / 备答】" + todo : "")); LOG.push({ pg: s._pg, t: s._title || "", say, todo, scr: s._scr }); };
  // 分幕页：大字幕名 + 水印汉字序号 + 底部进度条
  D.divider = (idx, actName, big, sub, railLabels) => { const s = D.slide(C.TINT); s._title = big + "（分幕页）"; s._scr.push("副标题：" + sub);
    D.T(s, "第 " + actName + " 幕", { x: X0, y: 1.75, w: 6, h: 0.35, fontSize: 12, color: mix(.5, C.TINT), charSpacing: 3 });
    D.T(s, big, { x: X0, y: 2.15, w: 10, h: 1.6, fontSize: 66, bold: true });
    D.T(s, sub, { x: X0, y: 3.9, w: 9.5, h: 0.6, fontSize: 19, color: mix(.62, C.TINT) });
    D.T(s, ["壹", "贰", "叁", "肆"][idx], { x: 8.7, y: 2.6, w: 4.5, h: 4.9, fontSize: 280, bold: true, color: mix(.06, C.TINT), align: "right", valign: "bottom" });
    D.rail(s, 6.55, railLabels, idx); D.notes(s); return s; };
  // 用于“几级/几步”框架的换场页：当前级高亮
  D.level = (i, levels, ex, leftLab, rightLab) => { const s = D.slide(C.LIGHT); const L = levels[i]; s._title = "换场：" + L[0]; s._scr.push("副标题：" + L[1]);
    D.T(s, L[3] || "", { x: X0, y: 1.6, w: 6, h: 0.35, fontSize: 12, color: mix(.5), charSpacing: 3 });
    D.T(s, L[0], { x: X0, y: 2.0, w: 10, h: 1.4, fontSize: 60, bold: true, color: L[2] });
    D.T(s, L[1], { x: X0, y: 3.45, w: 11.6, h: 0.55, fontSize: 19, color: mix(.65), fit: "shrink" });
    if (ex) D.T(s, "例子：" + ex, { x: X0, y: 4.1, w: 11.6, h: 0.45, fontSize: 15, color: mix(.5), fit: "shrink" });
    const cw = (W - 0.18 * (levels.length - 1)) / levels.length;
    levels.forEach((a, k) => { const x = X0 + k * (cw + 0.18), on = k === i;
      s.addShape(pres.shapes.RECTANGLE, { x, y: 5.5, w: cw, h: on ? 0.06 : 0.025, fill: { color: on ? a[2] : mix(.15) }, line: { type: "none" } });
      D.T(s, (k + 1) + "  " + a[0], { x, y: 5.62, w: cw, h: 0.35, fontSize: 13, bold: on, color: on ? a[2] : mix(.4) }); });
    if (leftLab) D.T(s, leftLab, { x: X0, y: 6.15, w: 4, h: 0.3, fontSize: 10.5, color: mix(.45) });
    if (rightLab) D.T(s, rightLab, { x: XR - 4, y: 6.15, w: 4, h: 0.3, fontSize: 10.5, color: mix(.45), align: "right" });
    D.notes(s); return s; };
  // 输出 PPTX + 讲稿 Markdown（带每页“屏幕上的字”，便于审阅和脱敏）
  D.save = async (pptxPath, mdPath) => {
    await pres.writeFile({ fileName: pptxPath });
    if (mdPath) { const zh = t => (t.match(/[\u4e00-\u9fff]/g) || []).length; const tot = LOG.reduce((a, d) => a + zh(d.say), 0);
      let md = `# ${opts.title || "讲稿"}\n\n> ${LOG.length} 页 · 口播约 ${tot} 汉字（每分钟 280 字约 ${Math.round(tot / 280)} 分钟）\n\n---\n\n`;
      LOG.forEach(d => { md += `## ${d.pg}｜${d.t}\n\n${d.say}\n\n`; if (d.todo) md += `> 待补 / 备答：${d.todo}\n\n`; md += "---\n\n"; });
      fs.writeFileSync(mdPath, md); fs.writeFileSync(mdPath.replace(/\.md$/, "") + ".log.json", JSON.stringify(LOG)); }
  };
  return D;
}
module.exports = { createDeck, C, FONT, X0, W, XR, mix, mixc };
