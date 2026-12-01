# steps.override.json 规范

这是“静态版面”和“点击节奏”之间唯一的契约文件。渲染层（Remotion / HTML）不改版面数据，只读它决定“每个元素第几步出现、怎么出现”。

## 顶层
```json
{
  "version": 1,
  "unit": "inch",
  "canvas": [13.333, 7.5],
  "px_per_inch": 144,
  "deck_version": "V43",
  "playback": { "default": "auto_slow", "dwell_ms": 200, "step_frames": 35, "rise_frames": 14 },
  "rules": { "step0": "...y < 1.6...", "final": "...y ≥ 6.38...", "match": "...", "unmatched": "...", "arrows": "...", "image_caption": "...", "auto_pages": "..." },
  "pages": { "1": {...}, "2": {...} }
}
```
- 坐标一律用英寸、PPT 画布坐标；渲染到 1920×1080 时乘 `px_per_inch`（=144）。
- `rules` 里的 `top`（1.6）/`bottom`（6.38）阈值由 build_steps.py 写入，check_coverage.py 从中读回，**两边必须一致**。
- `deck_version` 用于版本追溯；`playback.default` 取 `manual` / `auto_slow`；`auto` 页仍由页对象的 `auto: true` 控制。auto_slow 的 dwell 与帧数是建议值，渲染层可映射到自己的时间轴。
- 元素 `id` 必须页内唯一，约定 `p{页号}-z{z序}-s{shape_id}`；同页 table/text 可能共享 shape_id，靠 z 序区分。渲染层不得重命名 id。
- 页码键是 1-based 幻灯片序号；渲染数组是 0-based，在 loader 边界转换。页序变化后必须重新抽取、重新拆步，不要沿用旧配置。

## 页对象
```json
"27": {
  "title": "示例页",
  "auto": false,
  "steps": [
    {"step": 1, "label": "四个环节", "regions": [[0,1.6,13.4,3.6]], "stagger": "left_to_right", "cue": "这条线把四类环节串了起来"},
    {"step": 2, "label": "右下：一组素材，一步出齐", "regions": [[4.6,3.6,13.4,6.38]], "gif": "play_on_enter", "cue": "大家看右下角"},
    {"step": 3, "label": "左下：前后对比", "regions": [[0,3.6,4.6,6.38]], "cue": "大家看左下角"},
    {"step": 4, "label": "底栏 / 回到主线", "regions": [[0,6.38,13.4,7.5]], "final": true, "cue": "所以这类场景也是“组合用”"}
  ]
}
```
- `auto: true`：封面、分幕、换场、结尾。进入后按阅读顺序自动错开入场，`steps` 为空。
- `regions`：`[x0,y0,x1,y1]`，可多个。元素按**中心点**归属；多个步骤都命中时**先写的步骤优先**（可利用这一点做“右上先出、其余后出”的 L 形区域）。
- `label`：给人看的说明，也是 agent 在版面变化后调整 region 的依据。
- `cue`：该步在讲稿里 ▶ 后的首句（自动截取），用于讲稿高亮和版本漂移时定位。
- `final_cue`：只写在 build_steps 的 spec 输入里；当底栏步在 says.txt 中没有 ▶ 时，用它补一句收束话，build_steps 会写进标注版并告警。

## 可选字段（每步）
| 字段 | 取值 | 含义 |
|---|---|---|
| `stagger` | `left_to_right` / `top_to_bottom` / `reading` / `rows` | 步内多元素依次错开约 4 帧 |
| `counter` | `true` | 本步内的数字从 0 滚到目标值；回退/重进直接终值 |
| `chart` | `grow` | 柱子从底部长出 |
| `table` | `rows_fast` | 表格逐行快速出现 |
| `video` | `play` | 本步出现时开始播放，离开页面暂停 |
| `gif` | `play_on_enter` | 同上（GIF 回退重播可接受） |
| `order` | `arrow_first` / `arrow_after` / `left_first` | 步内特殊先后；默认箭头先画，页面明确“箭头随后”时用 `arrow_after` |
| `final` | `true` | 底栏 / 回到主线，固定最后一步 |

## 归属规则（渲染层与 check_coverage.py 一致）
1. 中心点 y < top → step 0（进页自动出现）。
2. 中心点 y ≥ bottom → final 步。
3. 其余按 regions 先匹配先得。
4. 未命中 → 最近步骤，并写入 QA 报告（这通常意味着版面与配置有漂移）。
5. 箭头/连线（`kind=arrow`）→ 跟随右侧或下方最近的非箭头元素，同步内先于目标绘制；`order` 可改为随后。
6. 图片与正下方图注同一步（region 画大一点把图注包进去）。
7. 每张幻灯片必须出现在 `pages` 中：`auto: true` 或至少 1 步；缺页、多页、空 steps 都由 check_coverage 报出。
8. 最后一步终态与 PPT 一致；GIF/视频区域会因当前帧产生差异，遮罩或单独设阈值，不要当成版面错误。

## 版本漂移
版面改了而配置没改，会表现为**空步骤**或**未匹配元素**。处理顺序：看 `label` 和 `cue` 理解这一步原本要出什么 → 调 region → 重跑 check_coverage.py 直到 issues=0。不要靠改讲稿或改版面去迁就配置。

页数或页序变了（V40→V41 这类）不算普通漂移：要重新抽 slides.json、重新拆步并重数按键；旧 steps 不能按标题或页号直接复用。
