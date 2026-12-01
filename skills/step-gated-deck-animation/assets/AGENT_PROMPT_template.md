# 给渲染 agent 的任务说明模板：步骤门控（按一下出一组 / 自动慢速）

> 使用前替换 {{…}}。

## 目标
在现有渲染层（{{Remotion / HTML}}）上加步骤门控，效果同 PowerPoint“按一下出一组”；用户说“不要按、缓慢出现”时用 `auto_slow`。**不改版面、配色、文字**，不重写 {{slides.json / groups.ts}}。

## 输入
1. `steps.override.json`：每页步骤划分（规范见附带说明或下文），含 `deck_version` 与 `playback`。
2. `script_click_marked.md`：讲稿，【▶n】= 该页第 n 步的按键位置。
3. （可选）`assignment.json`：check_coverage.py 已算好的“元素 id → 步骤”映射，可直接用；若元素 id 与渲染层不一致，按同样规则自行归属。
4. `slides.json` / 现有分组：元素 id、包围盒、类型；id 约定 `p{页}-z{z序}-s{shape_id}`，页内唯一。
5. `coverage_summary.json`：页数、auto/gated 页、总步数、空步骤、未匹配、重复 id。

## 归属规则
- 配置页号是 1-based，渲染数组是 0-based；在 loader 边界统一 `pageNo = index + 1`，首末页各测一次。
- 中心点 y < {{1.6}} 英寸：第 0 步，进页自动出现。
- 中心点 y ≥ {{6.38}}：最后一步（final）。
- 其余按 `regions`（英寸，×144 得像素）先匹配先得；未命中归最近步骤并写入报告。
- 箭头/连线跟随它指向的元素，默认同步内先画；`order: "arrow_after"` 时随后。图片与图注同一步。
- `auto: true` 页：进页按阅读顺序自动错开入场，不需要按键。
- 可选字段：stagger（步内错开 4 帧）、counter（本步开始滚数字）、chart: grow、table: rows_fast、video/gif（本步出现时播放）、order。

## 播放模式
- `manual`：→ / 空格 / 点击下一步；最后一步后再按翻页；← 回上一步终态。
- `auto_slow`：进页出 step0，之后每 `dwell_ms` 自动走一步；单步动画约 35 帧（约 1.17 秒），合计约 1.4 秒/步。本页最后一步停住，**翻页仍手动**。
- `auto` 页：进页自动错开，无按键、无步骤。
- 深链 `#页.步` 或 ← 回退时 `staticHold=true`，不自动前进；按下一步/翻页时清除。
- `A` 切换 auto/manual 并清 hold；`N` 打开点击标注讲稿并高亮当前步 ▶，同时暂停自动；`Shift+R` 重置本页并回到 auto；`F` 全屏。

## 实现约束
- 状态机：`autoMode && !staticHold && !notesOpen && settled && 是 gated 页 && step < lastStep` 才自动前进。
- 当前步动画入场；之前步终态；未来步不挂载（GIF/视频/数字进入该步才启动）。
- 数字：当前步从 0 滚到目标；之前步直接终值（哨兵 -999）；回退不重播。
- 表格：当前步按行快速出现（约 2.5 帧/行）；之前步全部可见。
- 动画只由“当前步 + 步内帧”驱动（spring / interpolate），不用 CSS 定时器/全局时间。
- 入场：位移 ≤16px + 透明度，或描边生长；单步 ≤0.8 秒；步内错开 4 帧。
- 步骤配置独立于版面数据，由 loader 合并。
- Remotion 时长 N 帧的最后一帧是 N-1；结束回调/endRef 用 `duration - 1`。
- 播放器重挂载后 `play()` 可能丢失：在 frame ≤ 1 时重试 kick（如 10×140ms）。
- 讲稿面板的点击/滚动不得触发 stage 下一步；加 `data-no-advance` 或 stopPropagation。
- 内容/标签/箭头语义有误时不要渲染层打补丁，退回上游改 PPT 和讲稿。

## 验收（全部通过并提交报告）
1. 覆盖清单：版面页数 = 配置页数；auto / gated 页数、总步数、空步骤、未匹配、重复 id 全部列出，`issues=0`。
2. 无空步骤；若有，说明 region 与当前版面漂移，按 label / cue 调整并记录。
3. 每页最后一步终态与静态 PPT 像素对比通过（阈值沿用）；GIF/视频区域按当前帧会差，遮罩或单独放宽并记录。
4. 每步终态截图拼 contact sheet，检查重叠、箭头先于起点出现、GIF 首帧、数字终值。
5. 步内按键总数 = {{N}}；不一致逐页列出。
6. N 键讲稿中 ▶ 数 = 各页步数；连续 ▶ / 空 cue 已报错，`final_cue` 补的句子已标注。
7. auto_slow：第 1 页初始能自动走；中间页约 1.4 秒/步；最后一步停住不自动翻页；`A` 能切 manual。
8. 跑验收矩阵：第 1 页、中间 gated、auto 页、最后一页、深链、← 回退、讲稿打开、全屏。
9. 离线：解压 zip 到临时目录，`file://` 打开，逐页检查图片/GIF/翻页/深链，console 无错误。
10. 报告写清：版本、页数/步数、播放模式、QA 截图路径、已知差异。

## 交付顺序
先做 {{P1, P2, P3}} 三页 demo（步内 stagger + 箭头 / 媒体 + 顺序 / 数字滚动 + 最多步数），附每步截图；确认后**全量铺开**并交验收报告，不要停在 demo。
