---
name: step-gated-deck-animation
description: 把已定稿的静态 ppt（pptx 或其网页/remotion 渲染版）做成“按一下出一组内容”或“自动慢速逐步出现”的演示动效：按讲稿拆步、在讲稿里用 ▶ 标按键位置、生成 steps.override.json（区域归属 + 出场方式 + 播放模式）、用 slides.json 校验每个元素恰好归入一步，并给渲染 agent 出任务说明与验收标准。use when the user wants click-by-click / build animations, 步进播放、按一下出一下、逐步出现、缓慢动画、自动播放、动效演示, wants to turn a deck into a remotion or html presenter with step gating or auto-slow reveal, or asks how to split slides into animation steps or write the steps json.
---

# Step-Gated Deck Animation

思路：**版面不动，只加一份“节奏配置”**。静态 PPT 是唯一的版面来源；`steps.override.json` 只描述“哪个区域第几步出现、怎么出现、是按键还是自动慢速”；讲稿用 ▶ 标出按键/自动步位置。三者对齐后交给渲染层（Remotion/HTML）实现。

## 工作流

1. **拿到两样上游输入并冻结版本**：定稿 PPTX + 逐页讲稿（`### 页号` + 口播的 says.txt）；渲染层现状（是否已有 slides.json/分组）是交付时要问清的现状，不算上游内容输入。讲稿和 PPT 的页数、页序、版本必须一致，不一致先对齐；页序一改，旧 steps 直接作废重做。上游就是 `editorial-tech-deck` 产出的定稿 pptx + says.txt；本 skill 是下游动效配置，不改版面。
2. **抽版面**：`python scripts/extract_slides.py deck.pptx slides.json` → 每页元素 id、类型（text/picture/table/chart/arrow/media/shape）、英寸包围盒、文字。id 必须是 `p{页}-z{z序}-s{shape_id}` 且页内唯一；重复 id 会让步骤归属吞元素。
3. **拆步**（按 [references/step-design.md](references/step-design.md)）：
   - 先读口播，按段落/“大家看左边”切步，再对照 slides.json 画 region；每页 3–4 步，最多 5–6。
   - 写 `spec.json`（完整格式见 `scripts/build_steps.py` 文件头与 `references/steps-schema.md`）。
   - 同时在 says.txt 每步对应位置插 `▶`；底栏没有对应口播的，在 spec 写 `final_cue`，build_steps 会补进标注版并告警；连续 `▶` 会报错。
   - 用户说“不要按、缓慢出现”时，拆步不变，播放模式设 `auto_slow`（见 [references/playback-and-qa.md](references/playback-and-qa.md)）。
   - demo 确认后要全量铺开：非 auto 页必须有 steps，不允许某些页静默漏配。
4. **生成并校验**：
   - `python scripts/build_steps.py spec.json says.txt out/ --slides slides.json` → `steps.override.json` + `script_click_marked.md`；必须输出 `OK`（▶ 数 = 步数、无意外重叠），并核对页数清单。
   - `python scripts/check_coverage.py slides.json out/steps.override.json out/` → 每页每步元素数、空步骤、未匹配元素、重复 id、缺页/多页，以及 `assignment.json`、`coverage_summary.json`。必须 `issues=0`；有问题改 region，不改版面和讲稿。
5. **交给渲染 agent**：复制 `assets/AGENT_PROMPT_template.md` 填好阈值、总按键数、播放模式和 3 个 demo 页，连同 steps.override.json、script_click_marked.md（转 docx 给讲者）、assignment.json、coverage_summary.json 一起打包。验收按 playback-and-qa.md 的矩阵跑，包含深链、回退、离线 zip。
6. **回复用户**：给文件 + 总页数/auto 页/gated 页/总按键数；说明播放模式（manual / auto_slow）、补了哪些口播、已知动图帧差；提醒“先 3 页 demo 再全量”和版面/讲稿漂移的风险。

## 硬规则
- 步骤跟口播，不跟元素类型；页内出现顺序 = 讲稿顺序。
- 标题第 0 步自动出；底栏/回到主线固定最后一步；封面、分幕、换场、结尾 `auto`。
- 一步多元素用 `stagger`，不要一卡一步；媒体组（多 GIF）一步出齐。
- 数字滚动、视频/GIF 播放都挂在所在步骤；回退显示终态，不重播滚动。
- 最后一步终态必须与静态 PPT 像素一致（渲染层验收）；GIF/视频区域按当前帧会差，遮罩或单独放宽阈值并记录。
- 坐标单位英寸，阈值默认 top=1.6 / bottom=6.38（16:9 编辑风版式）；版式不同就用 `--top/--bottom` 调，并保持两脚本一致。
- 页码在配置里是 1-based，渲染数组是 0-based；在 loader 边界统一 `pageNo = index + 1`，首末页各测一次。
- 元素 id 页内唯一（`p页-z序-sID`）；同页 table/text 可能共享 shape_id，重复会导致空步骤或元素被吞。
- 全量铺开要查“版面页 vs 配置页”：缺页、多页、空 steps、auto 页带 steps、非 auto 页 0 步都算问题。
- 默认 `auto_slow`：进页出 step0，之后约 1.4 秒一步，最后一步停住，翻页手动；深链/回退设 staticHold，不自动走。用户要点击时再切 `manual`。
- 当前步动画、之前步终态、未来步不挂载；数字当前步滚动、之前步 -999；表格当前步逐行；媒体进步骤才播。
- Remotion 时长 N 帧的最后一帧是 N-1；播放器重挂载后 `play()` 可能丢失，需重试 kick。

## 文件
- `scripts/extract_slides.py`：PPTX → slides.json（展开组合、识别箭头）。
- `scripts/build_steps.py`：spec + ▶ 讲稿 → steps.override.json + 点击标注版讲稿，校验 ▶/步数/重叠。
- `scripts/check_coverage.py`：按同一归属规则把元素分到步骤，报告空步骤/未匹配/重复 id/缺页多页，输出 assignment.json 与 coverage_summary.json。
- `references/steps-schema.md`：JSON 字段、可选效果、归属规则、版本漂移处理。
- `references/step-design.md`：拆步密度、固定规则、常见页型拆法、讲稿标注、demo 选页。
- `references/playback-and-qa.md`：manual / auto_slow / auto 三种播放模式、状态机、实现坑、全量铺开清单、验收矩阵、离线交付。
- `assets/AGENT_PROMPT_template.md`：给渲染 agent 的任务说明模板（播放模式、交互、实现坑、10 条验收）。
