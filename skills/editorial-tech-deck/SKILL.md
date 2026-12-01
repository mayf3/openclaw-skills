---
name: editorial-tech-deck
description: 制作“编辑刊物风”的中文技术分享 / 内部汇报 PPT（可编辑 pptx + 逐页讲稿），藏青/青/金配色、微软雅黑、结论式标题、分幕页与换场页、案例页带“回到主线”、一套框架从开头贯穿到结尾；并支持按“听众预测”多轮审稿、素材贴版与版本迭代。use when the user asks to make, revise or review a chinese talk/presentation deck (技术分享、内部分享、汇报、讲稿、ppt、演讲稿), wants this editorial deck style, place local images/videos/GIFs into specific pages, iterate a deck across versions, or wants a deck with reviewer comments, speaker notes or material placeholders.
---

# Editorial Tech Deck

产出两样东西：**可编辑 PPTX**（讲稿写进演讲者备注）+ **逐页讲稿**（md/docx）。用 `scripts/deck_lib.js`（pptxgenjs）生成，不用截图、不用 HTML 导出。

## 工作流

1. **定骨架再写页**（先和用户对齐，不要一上来出 40 页）
   - 一句话题目 + 一套贯穿框架（如“看见 / 看懂 / 用上 / 留下”）+ 2–4 幕。
   - 若有多级用法，先定清**分级标准**（如“错了后面有没有人兜底 → 自己要补多少”），标准必须在各级间单调。
   - 列页表：页号、结论式标题、该页在框架中的位置、需要的素材。
2. **写口播**到 `says.txt`（格式 `### 页号` + 正文，页号=幻灯片序号，分幕页留空）。
   - 口语、短句；每页末句给下一页留钩子，下一页首句接住。
   - 术语首次出现解释一句；模型名留在屏幕，口播讲“能干什么”。
   - 口径、待确认、备答只进 `notes(s, todo)`，**不上屏**。
3. **写 deck 脚本**：复制 `scripts/example_deck.js`，按 [references/style.md](references/style.md) 用组件拼页。
   - 运行：`NODE_PATH=<你的 node_modules 路径> node my_deck.js <输出目录>（需自行安装 pptxgenjs）`；`createDeck({imgDir})` 指向素材目录。
   - `D.save(pptx, md)` 同时输出讲稿 md 和 `*.log.json`；md 用 `pandoc x.md -o x.docx` 转 Word。
4. **贴素材 / 版本迭代**：按 [references/media-and-versions.md](references/media-and-versions.md) 先盘点素材、建页码映射和 manifest；不拉伸，按面板裁切；配对图在版面上标角色和方向；GIF 先裁 ROI/时长再压预算；替换后归档旧素材。
5. **渲染自检**（每版必做）：`soffice` 转 PDF → `pdftoppm -r 32` 出缩略图拼图，看溢出、重叠、空白、图被拉伸；改动页再用更高 DPI 复查，GIF/视频确认首帧和播放。
6. **交付说明**：先一句结论，再列本轮改了什么（按页）、没照做的及原因、需要用户确认/补的素材。素材对应清单写成一段话（哪个文件放哪页哪个位置），方便用户本地补；文件名带版本号，不覆盖上一版。
7. **审稿迭代**：用户贴审稿意见时，按 [references/review.md](references/review.md) 逐条落实；与用户已确认的事实冲突时以用户为准并说明。结构稳定后只做最小修改，提醒“改完就停，进入试讲”。
8. **需要步进 / 自动慢速动效时**：定稿后交给下游 skill `step-gated-deck-animation`，输入本 skill 产出的 pptx + says.txt。交接前冻结页序、页数、says.txt 页号；确保无占位、标题/底栏在固定带、元素可寻址（不要把一步内容合成一张图或一个大组），并把素材 manifest 和版本说明一起给出。两个 skill 保持独立，本 skill 只管版面与口播。

## 硬规则
- 字体只用 Microsoft YaHei；箭头、加号、序号用形状，不用特殊字符。
- 一页一个结论；标题一行；底栏一句可复述的话；案例页底部用 `frame()`“回到主线”。
- 结尾不引入新框架、不放联系人/二维码；用同一框架回收（回看四关 → 上价值 → 回答题目）。
- 数字必须带口径；不同口径的数字不并列比较；没证据的结论先降调。
- 不编造事实、数字、模型名；缺的写进备注【待补】并向用户提问。
- 不贬低任何团队；截图涉及姓名/账号/内网地址时提醒打码。
- 生成阶段视频、GIF 用 `ph(..., "待放视频")` 占位并写明来源；贴版阶段按 media-and-versions 落位。用户上传的 .gif 先确认帧数 >1，可能是 JPEG。
- 素材先 `file`/`ffprobe`/`identify` 盘点，不按文件名猜；manifest 写清页、位置、裁切、循环。
- 不拉伸：用 `contain`/`cover`；多视角拼图先选 ROI，不把 2×4 压进方形框。
- 单页 GIF 目标 ≤8–10MB；超过先裁时长/ROI，再降 fps，不把可读性压没。
- 配对图在版面上写清左/右、生成/GT、训练方向；模型名用用户指定全名（如 `<模型全名>`），不用“大模型”代替。
- 文字压线/压框时移动整块到容器外，不做 1–2px 微调。
- 被替换的素材/版本移入 `archive/`，不删除；交付文件名带版本号。
- 时长估算：口播汉字 ÷ 280（快语速）+ 看图翻页时间；1 小时场次目标口播 35–45 分钟。

## 文件
- `scripts/deck_lib.js`：配色、网格、全部组件（slide/eyebrow/title/callout/frame/card/bar/flow/arrow/numdot/ph/img/divider/level/notes/save）。
- `scripts/example_deck.js` + `example_says.txt`：七种页型示例（封面、数字+图表、框架页、分幕页、案例页、换场页、结尾）。
- `references/style.md`：视觉规范（布局坐标、颜色用途、页型、组件选择）。
- `references/review.md`：审稿清单（结构、矛盾、口径、衔接、非技术听众、时长）。
- `references/media-and-versions.md`：素材盘点、页码映射、图片/视频/GIF 落位预算、配对图语义、版本交付与下游交接。
