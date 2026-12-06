---
name: ask-gpt
description: >
  通过 Brave CDP 将本地文本或图片发送到已登录的 ChatGPT，获取并存档回答。
  默认新会话；可用 --session-url 或 ASK_GPT_SESSION_URL 接续固定会话。
  适用于 ChatGPT 文本咨询、截图/生成图视觉审查。
---

# Skill: ask-gpt
# Ask GPT（Brave 已登录 ChatGPT · 文本+图片咨询）

把本地提示词（可附截图/PNG）通过 Brave CDP 发送到用户已登录的 ChatGPT，取回回答并存档。

## 会话模式

| 模式 | 参数 | 适用 |
|---|---|---|
| 默认 | 无 | 未配置 `ASK_GPT_SESSION_URL` 时新开会话；已配置时使用该固定会话 |
| 新建会话 | `--new-chat` | 强制新话题，不继承历史（忽略环境变量） |
| 固定会话 | 环境变量 `ASK_GPT_SESSION_URL` | 连续迭代同一项目，需要历史上下文 |
| 指定会话 | `--session-url <url>` | 接着某个已知对话继续（新会话 URL 会在结束时打印） |

固定会话通过环境变量配置，不写死在技能文件里：

```bash
export ASK_GPT_SESSION_URL="https://chatgpt.com/c/<conversation-id>"
```

`--new-chat` 与 `--session-url` 互斥。新会话结束后脚本会打印
`[ask-gpt] conversation: https://chatgpt.com/c/...`，需要连续追问时把它传给 `--session-url`。

每次运行都会新建标签页，不会劫持你正在使用的 ChatGPT 标签。

## 图片支持（--image）

通过 macOS 剪贴板 + CDP Cmd+V 模拟粘贴，把本地图片发给 ChatGPT 做视觉审查。适用于：
- 审查 ComfyUI 生成的角色/场景/镜头画面
- 对比裁剪前后效果
- 判断角色一致性/构图/角度是否符合要求

非 PNG 文件会先用 `sips` 转成临时 PNG 再写入剪贴板，复制完成后立即删除临时文件。
注意：本技能会覆盖系统剪贴板。

## 新回复门禁（关键行为）

发送前后各取一次页面轮次快照（`h4[data-conversation-role]` 计数 + 最后一轮文本）：

1. 发送后必须出现**新的用户轮**，否则 `SKILL_SEND_FAILED`，不记发送台账。
2. 等待回答时，必须出现**新的助手轮**；没有新轮就直接失败，绝不把上一轮旧回答当成本次结果。
3. 回答正文按真实标题（`ChatGPT 说：ChatGPT`）切分，不带标签残留。
4. 最后再核验一次新助手轮仍存在，才落盘。

这条门禁是为了防止"固定会话里旧回答被误认成新回复"。

## 前置条件（缺一即返回 SKILL_AUTH_EXPIRED 或 SKILL_CDP_UNAVAILABLE）

1. Brave 正在运行且带远程调试端口 9222（`curl -s http://localhost:9222/json/version` 可达即可）。
2. 用户在 Brave 里已登录 ChatGPT。
3. python3 + `websockets` + `python-socks`（CDP WebSocket 直连需要）。

## 隐私边界

调用即代表要发送的文字和图片会离开本机、发送给 OpenAI（使用你已登录的账号）。发送前自查内容是否有权分享。涉及 token、secret、password、Bearer 的字符串**必须先脱敏**——脚本内置 `REDACT_PATTERN` 自动掩码，但范围有限，其他敏感信息请手动脱敏。**图片内容也可能包含敏感信息（生成的人像等），发送前自查。**

## 硬超时与降级

| 阶段 | 超时 | 降级退出码 |
|---|---|---|
| CDP 连接 | 10s | SKILL_CDP_UNAVAILABLE |
| 页面加载 + 输入区就绪 | 90s | SKILL_AUTH_EXPIRED |
| 发送后确认新用户轮 | 24s | SKILL_SEND_FAILED |
| 提交后等待回复稳定 | 120s | SKILL_NO_NEW_REPLY / SKILL_TIMEOUT |
| 总硬上限 | **180s** | SKILL_TIMEOUT |

没有出现新的助手轮 → `SKILL_NO_NEW_REPLY`；已出现但内容持续变化/未稳定，或超过总硬上限 → `SKILL_TIMEOUT`。短回答同样按"连续两次相同"判定稳定，不受长度限制。

收到 `SKILL_AUTH_EXPIRED` = ChatGPT 登录失效/验证页面——**通知 Owner 重新登录**。

## 发送节流

| 限额 | 默认值 |
|---|---|
| 两次发送最小间隔 | 15 分钟（+0~3 分钟抖动，避免并行任务撞点） |
| 单日上限 | 100 条 |

台账：`~/.local/share/ask-gpt-send-ledger.json`（可用 `ASK_GPT_SEND_LEDGER` 覆盖）。触发限额时如实报告还需等待的分钟数，不要绕过或立即重试。

## 用法

```bash
# 纯文本（默认新会话）
python3 .../ask_gpt.py --prompt "审阅以下..." --out /tmp/gpt-answer.txt

# 新话题评审（显式新建会话，不继承历史）
python3 .../ask_gpt.py --new-chat \
  --prompt-file /tmp/review-request.md \
  --out /tmp/gpt-review.txt

# 带图片（截图/生成图/裁剪图）
python3 .../ask_gpt.py \
  --image /path/to/screenshot.png \
  --prompt "请审查这张图的构图和人物姿态是否符合要求" \
  --out /tmp/gpt-review.txt

# 只验证导航与输入区就绪，不发送
python3 .../ask_gpt.py --new-chat --dry-run --prompt "自检"

# 接着上一次新会话继续
python3 .../ask_gpt.py --session-url https://chatgpt.com/c/<id> \
  --prompt "基于上一条回答继续..." --out /tmp/gpt-followup.txt

# 用环境变量固定会话（不继承历史时仍用 --new-chat 覆盖）
export ASK_GPT_SESSION_URL="https://chatgpt.com/c/<id>"
python3 .../ask_gpt.py --prompt "基于上一条回答继续..." --out /tmp/gpt-followup.txt
```

- `--image <path>`：图片路径（PNG 直接粘贴，其他格式自动转 PNG）。可单独发送（不要求 prompt）。
- `--new-chat`：布尔开关，放在参数任意位置均生效。
- `--dry-run`：只为验证页面可达/输入区就绪，不输入、不发送、不记台账，也不受发送节流限制。
- `--session-url` / `ASK_GPT_SESSION_URL`：必须是已有的 chatgpt.com 对话 URL，否则返回 `SKILL_INVALID_INPUT`。

## 兼容性

轮次与回答识别使用中英文界面文案（`ChatGPT 说` / `ChatGPT said`）。其他语言界面或 ChatGPT 改版后可能识别不到轮次；此时请检查页面状态并调整脚本中的选择器。

## 与其他技能的关系

- 文章/稿件审阅请用 `gpt-review`（内置审稿 prompt 模板与主审交叉比对流程）；本技能只负责通用咨询与取回回答。
