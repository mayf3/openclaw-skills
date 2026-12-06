---
name: ask-gemini
description: 通过 Brave 里已登录的 Gemini 会话做视觉咨询——把本地截图自动上传给 Gemini 并取回文字建议。凡是用户想"问问 Gemini / 让 Gemini 看看截图 / 发图给 AI 问优化意见"，或需要把界面/图表/设计稿截图交给多模态模型评审时都用本技能。不含普通网页搜索（那是 brave-browser-agent 的事）。
---

# Ask Gemini（Brave 已登录会话 · 截图视觉咨询）

把本地图片自动上传到用户 Brave 浏览器里已登录的 Gemini，连同一段提示词一起发送，取回回答并存档。

## 前置条件（缺一即报告，不要自行安装或重启）

1. Brave 正在运行且带远程调试端口 9222（用 `brave-browser-agent` 技能的 `check_cdp.py --quick` 检查；不可用时告诉用户怎么开，**永远不要自己启动/重启/杀掉浏览器**）。
2. 用户在 Brave 里已登录 Gemini（脚本会检测登录页并中止）。
3. python3 + `websockets` 包（brave-browser-agent 的既有依赖，通常已装）。
4. macOS `sips`（压缩图片用；缺失或失败时打印警告并按原图发送）。

## 隐私边界

调用即代表要发送的截图和文字会离开本机、上传到 Google 的 Gemini 服务（使用你已登录的账号）。调用前自查：要发送的截图/文字是用户有权对外分享的内容。涉及密钥、订单、孩子信息的截图先打码再发。任何项目都适用。

## 用法（一条命令跑完全程）

```bash
python3 <skill_dir>/scripts/ask_gemini.py \
  --images /tmp/shot1.png /tmp/shot2.png \
  --prompt "以资深 UI 设计师身份评价这两张界面截图，按优先级给出 5 条可执行建议" \
  --out /tmp/gemini-answer.txt
```

- `--images`：1~6 张，png/jpg 均可。png 且 >300KB 会自动用 sips 压成 ~1000px 临时 JPEG（控制 base64 体积，发送前即删除）。
- `--prompt` 或 `--prompt-file`：提示词。写清楚**背景（什么项目/什么引擎）+ 你要的角度 + 输出格式**，Gemini 在没有图片时也能给出可用回答。
- `--out`：回答文本存档路径（默认 `/tmp/gemini-answer.txt`）；stdout 也会打印前 6000 字符。
- `--close`：结束后关闭创建的标签（默认保留，方便用户亲自查看对话）。
- `--tab <id>`：复用已有标签而不是新建；脚本会导航到 Gemini 首页，**不要指向正在使用的对话**。
- `--wait <秒>`：回答最长等待秒数（默认 240）。
- `--text-only-ok`：图片上传失败时仍发送纯文本（默认直接失败，避免误以为图已发送）。

## 默认模型与思考等级（2026-11-17 设定）

脚本每次运行会**幂等确保** Gemini 界面处于 **模式 Hydrogen + 思考等级 高（超级详尽）**：

- 状态读自模式选择器按钮 aria-label（`当前模式为“Hydrogen 高”`；新对话不带等级后缀）与菜单内 `menuitemradio` 的 `aria-checked`。
- 已符合 → 零点击直接发送；不符 → 点选并回读验证后才发问。
- 可用 `--model` / `--thinking`（低/中/高）临时覆盖；不传即用此默认。
- 真实踩坑记录：三档 radio 藏在“思考等级”子菜单里，必须先点该条目展开才能读到/点到；新对话思考等级默认回“低”，所以每次运行通常都会执行一次“低→高”的调整（日志显示“已调整”是正常行为）。

## 兼容性

脚本按当前 Gemini Web UI（中文界面）的选择器与 aria-label 编写。Gemini 改版或切换界面语言后，模式/思考等级识别可能失效（脚本会打印警告并继续用当前状态发送）。此时请检查页面实际状态，必要时调整脚本中的选择器。

## 工作流程（脚本已内置，了解即可）

1. 检查 CDP → `PUT /json/new` 创建新标签（**必须 PUT**，GET 会 405）→ 导航到 `https://gemini.google.com/app` → 等输入区出现。
2. 图片逐张转 base64，通过**合成粘贴事件**注入输入区：
   `ClipboardEvent('paste', {clipboardData: DataTransfer(含 File)})` 派发到 `rich-textarea div[contenteditable=true]`。
   成功标志：页面出现 `img[src^="blob:"]`。
3. 聚焦输入区 → `document.execCommand('insertText', ...)` 写入提示词 → 点击 `button[aria-label*=发送|Send]`。
4. 轮询 `body.innerText.length`，连续 6 次（×2 秒）不变视为回答完成；提取最后一个 `message-content` 块存档。

## 踩过的坑（每条都真实浪费过时间，绕行方案已写死在脚本里）

| 坑 | 症状 | 已内置的绕行 |
|---|---|---|
| macOS 系统级 SOCKS 代理 | websocket 连 127.0.0.1:9222 报 `requires python-socks` | 脚本启动时强制 `os.environ["NO_PROXY"]="127.0.0.1,localhost"` |
| `/json/new` 用 GET | 405 Method Not Allowed | 用 `curl -X PUT` 或 urllib PUT |
| Gemini 输入区**没有** file input，合成 drop 事件被无视（信任检查） | 附了图但无反应 | 唯一可靠通道是**合成 paste**（已验证 4 张同时成功） |
| `Page.setInterceptFileChooserDialog` | 实测未捕获到 fileChooserOpened | 不要走这条路 |
| 回答是否结束 | 发送按钮消失时机不稳定 | 以 innerText 长度连续稳定为准，而非按钮状态 |
| 未登录 | 页面出现 accounts.google.com 链接 | 检测到即中止并报告"请先在 Brave 里登录 Gemini" |

## 失败处理

- 任一步失败（无 CDP / 未登录 / 粘贴后无 blob 预览 / 超时无回答）：如实报告失败点与建议动作，**不要**静默降级为"凭空编一个 Gemini 的回答"。
- 图片上传失败时默认直接失败（exit 1），不会静默改发纯文本；只有显式加 `--text-only-ok` 才会继续，并明确告知"图没传上，Gemini 是基于文字描述回答的"。

## 测试记录

- 2026-11-16 实战：某 H5 界面优化——4 张界面截图，两轮问答（第二轮含粘贴上传），建议已落地为代码。
- 2026-11-16 端到端：脚本化 2 张 PNG + 短提示词，上传（blob ×2）→ 回答取回，全流程通过。
- 2026-11-17 用例 A：3 图 + 表格输出——格式遵循、内容有效 ✓
- 2026-11-17 用例 B：单图 + "三句话以内"——长度约束遵循，--out 落盘正确 ✓
- 2026-11-17 边界：不存在的图片路径——本地预校验拦截（exit 2），不再先开标签后失败 ✓
- 2026-11-17 模式/思考等级默认配置：Hydrogen+高，幂等确保逻辑（读 aria-label + menuitemradio aria-checked，子菜单需先展开）端到端验证 ✓（新对话默认低→自动调高）。顺带修复 /json/close 非 JSON 响应的解析崩溃。
