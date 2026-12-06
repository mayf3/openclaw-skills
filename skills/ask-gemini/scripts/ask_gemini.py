#!/usr/bin/env python3
"""ask_gemini.py —— 通过 Brave 已登录的 Gemini 会话上传图片并提问，取回回答。

用法:
  python3 ask_gemini.py --images a.png b.jpg \
      --prompt "以资深 UI 设计师身份评价这些截图，给出 5 条建议" \
      --out /tmp/answer.txt

前置: Brave 运行中且带 CDP 9222；Gemini 已登录。详见 SKILL.md。
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import re
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

# 关键坑：macOS 系统级 SOCKS 代理会劫持到 127.0.0.1 的 websocket 连接，
# websockets 库报 "requires python-socks"。必须在连接前强制直连。
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

CDP_HTTP = "http://127.0.0.1:9222"
GEMINI_URL = "https://gemini.google.com/app"

# 默认模型与思考等级（2026-11-17 用户设定）：模式 Hydrogen + 思考等级 高。
# ensure_model_and_thinking() 幂等确保——已是目标状态则只读跳过，不点击。
DEFAULT_MODEL = "Hydrogen"
DEFAULT_THINKING = "高"


def http(method: str, path: str) -> dict:
    req = urllib.request.Request(CDP_HTTP + path, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def http_put_json(method: str, path: str) -> dict:
    req = urllib.request.Request(CDP_HTTP + path, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        try:
            return json.loads(r.read())
        except json.JSONDecodeError:
            return {}


def prep_image(path: str) -> tuple[str, str]:
    """返回 (b64, mime)。png 且 >300KB 时用临时 JPEG 压缩，不在原图旁落盘。"""
    raw = open(path, "rb").read()
    if path.lower().endswith(".png") and len(raw) > 300_000:
        fd, jpg_path = tempfile.mkstemp(prefix="ask-gemini-", suffix=".jpg")
        os.close(fd)
        try:
            subprocess.run(
                ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "62",
                 "--resampleWidth", "1000", path, "--out", jpg_path],
                check=True, capture_output=True, timeout=30)
            with open(jpg_path, "rb") as fh:
                raw = fh.read()
            mime = "image/jpeg"
        except (subprocess.SubprocessError, FileNotFoundError):
            print(f"警告：sips 不可用或压缩失败，按原图发送: {path}", file=sys.stderr)
            mime = "image/png"
        finally:
            try:
                os.remove(jpg_path)
            except OSError:
                pass
    else:
        mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
    return base64.b64encode(raw).decode(), mime


async def ensure_model_and_thinking(evaluate, model: str, thinking: str) -> str:
    """幂等确保 Gemini 的模式（模型）与思考等级。返回状态描述；失败返回空串。

    UI 结构（2026-11-17 实测）：
    - 模式选择器按钮 aria-label 自带当前状态："当前模式为“Hydrogen 高”"（模式+思考等级同串）
    - 主菜单：模式项（Hydrogen/Argon/Carbon/3.1 Pro/3.5 Flash-Lite）+ 思考等级子菜单
    - 思考等级三档：低 Fast and efficient / 中 深度适中 / 高 超级详尽
      （role=menuitemradio，aria-checked 标识当前档，textContent 以档名开头）
    """
    OPEN = ("(function(){const b=[...document.querySelectorAll('button')]"
            ".find(x=>(x.getAttribute('aria-label')||'').includes('打开模式选择器'));"
            "if(!b)return 'no-selector';b.click();return 'ok';})()")
    READ_LABEL = ("(function(){const b=[...document.querySelectorAll('button')]"
                  ".find(x=>(x.getAttribute('aria-label')||'').includes('打开模式选择器'));"
                  "return b?(b.getAttribute('aria-label')||''):'no-selector';})()")

    cur = await evaluate(READ_LABEL)
    if cur == "no-selector":
        return ""
    m = re.search(r"当前模式为[“\"]([^”\"]+)[”\"]", str(cur))
    parts = m.group(1).split() if m else []
    cur_model = parts[0] if parts else ""
    cur_thinking = parts[1] if len(parts) > 1 else ""

    async def open_menu():
        await evaluate(OPEN)
        await asyncio.sleep(1.8)

    changed = False
    # 1) 模式不符 → 点选
    if cur_model.lower() != model.lower():
        await open_menu()
        pick = await evaluate(
            f"(function(){{const want={json.dumps(model)}.toLowerCase();"
            "const items=[...document.querySelectorAll('[role=menuitem], [role=menuitemradio]')];"
            "const t=items.find(x=>(x.textContent||'').trim().toLowerCase().includes(want));"
            "if(!t)return 'no-item:'+want;t.click();return 'picked';})()")
        if not str(pick).startswith("picked"):
            print(f"模式 {model} 未在菜单中找到（{pick}）", file=sys.stderr)
            return ""
        changed = True
        await asyncio.sleep(1.5)
        cur = await evaluate(READ_LABEL)
        m = re.search(r"当前模式为[“\"]([^”\"]+)[”\"]", str(cur))
        parts = m.group(1).split() if m else []
        cur_thinking = parts[1] if len(parts) > 1 else ""

    # 2) 思考等级：label 可能不带等级后缀（新对话）——开菜单读实际 aria-checked 再决定
    if cur_thinking != thinking or not cur_thinking:
        await open_menu()
        # 三档 radio 藏在“思考等级”子菜单里——先展开（已展开时点击无副作用）
        await evaluate(
            "(function(){const items=[...document.querySelectorAll('[role=menuitem]')];"
            "const t=items.find(x=>(x.textContent||'').includes('思考等级'));"
            "if(!t)return 'no-sub';t.click();return 'expanded';})()")
        await asyncio.sleep(1.2)
        actual = await evaluate(
            "(function(){const radios=[...document.querySelectorAll('[role=menuitemradio]')]"
            ".filter(x=>/超级详尽|深度适中|Fast and efficient/.test(x.textContent||''));"
            "const cur=radios.find(x=>x.getAttribute('aria-checked')==='true');"
            "return cur?(cur.textContent||'').trim().charAt(0):'?';})()")
        if str(actual) == thinking:
            await evaluate(
                "document.activeElement&&document.activeElement.dispatchEvent"
                "(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));'esc'")
            await asyncio.sleep(0.4)
            return f"模式={model} 思考等级={thinking}（原状态符合）"
        pick = await evaluate(
            f"(function(){{const want={json.dumps(thinking)};"
            "const radios=[...document.querySelectorAll('[role=menuitemradio]')]"
            ".filter(x=>/超级详尽|深度适中|Fast and efficient/.test(x.textContent||''));"
            "const t=radios.find(x=>(x.textContent||'').trim().startsWith(want));"
            "if(!t)return 'no-level:'+want;t.click();return 'picked';})()")
        if not str(pick).startswith("picked"):
            print(f"思考等级 {thinking} 未找到（{pick}）", file=sys.stderr)
            return ""
        changed = True
        await asyncio.sleep(1.2)
        cur = await evaluate(READ_LABEL)
        m = re.search(r"当前模式为[“\"]([^”\"]+)[”\"]", str(cur))
        parts = m.group(1).split() if m else []
        cur_thinking = parts[1] if len(parts) > 1 else ""
        if cur_thinking != thinking:
            print(f"思考等级设置后验证不符（{cur_thinking}）", file=sys.stderr)
            return ""

    if not changed:
        # 状态已符合，无需打开菜单
        return f"模式={model} 思考等级={thinking}（原状态符合）"

    # 关闭菜单（Esc）
    await evaluate(
        "document.activeElement&&document.activeElement.dispatchEvent"
        "(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));'esc'")
    await asyncio.sleep(0.6)
    return f"模式={model} 思考等级={thinking}（已调整）"



async def run(args) -> int:
    import websockets

    # 1) CDP 可用性 + 创建/复用标签
    try:
        http("GET", "/json/version")
    except OSError as exc:
        print(f"CDP 不可达（Brave 需要 --remote-debugging-port=9222 启动）: {exc}", file=sys.stderr)
        return 1

    if args.tab:
        tab_id = args.tab
    else:
        tab = http_put_json("PUT", "/json/new?about:blank")
        tab_id = tab["id"]
        print(f"[tab] 已创建 {tab_id}")

    with urllib.request.urlopen(f"{CDP_HTTP}/json/list") as r:
        tabs = json.loads(r.read())
    ws_url = next(t["webSocketDebuggerUrl"] for t in tabs if t["id"] == tab_id)

    # 2) 注入图片 + 提问 + 取答
    answer_saved = False
    async with websockets.connect(ws_url, max_size=64 * 1024 * 1024) as ws:
        mid = 0
        events: list[dict] = []

        async def send(method: str, params: dict | None = None) -> int:
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            return mid

        async def call(method: str, params: dict | None = None, timeout: float = 15) -> dict:
            m = await send(method, params)
            for _ in range(int(timeout * 20)):
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    continue
                data = json.loads(raw)
                if data.get("id") == m:
                    return data
                events.append(data)
            return {}

        async def evaluate(js: str) -> str:
            data = await call("Runtime.evaluate", {"expression": js, "returnByValue": True})
            return data.get("result", {}).get("result", {}).get("value", "<no value>")

        async def drain(seconds: float) -> None:
            for _ in range(int(seconds * 20)):
                try:
                    await asyncio.wait_for(ws.recv(), timeout=0.05)
                except asyncio.TimeoutError:
                    continue

        async def wait_for(js_predicate: str, timeout_s: float, poll: float = 0.5) -> str:
            deadline = time.time() + timeout_s
            while time.time() < deadline:
                r = await evaluate(js_predicate)
                if not str(r).startswith(("0", "no", "false", "<")):
                    return str(r)
                await drain(poll)
            return f"<timeout: {js_predicate[:50]}>"

        # 导航到 Gemini
        await call("Runtime.evaluate", {"expression": f"location.href='{GEMINI_URL}'"})
        state = await wait_for(
            "(function(){"
            "if (document.querySelector('rich-textarea, div[contenteditable=true]')) return 'ok';"
            "if (document.querySelector('a[href*=\\'accounts.google.com\\']')) return 'login';"
            "return '0'; })()", 30, 1.0)
        if state != "ok":
            if "login" in state:
                print("Gemini 未登录：请先在 Brave 里登录 Google 账号。", file=sys.stderr)
            else:
                print(f"Gemini 输入区未就绪（{state}）。", file=sys.stderr)
            return 1
        print("[1] Gemini 输入区就绪")

        # 默认配置：模式 Hydrogen + 思考等级 高（幂等——已是目标状态只读跳过）。
        model_state = await ensure_model_and_thinking(evaluate, args.model, args.thinking)
        if model_state:
            print(f"[1b] 模式/思考等级: {model_state}")
        else:
            print("[1b] 模式/思考等级设置失败（继续，用当前状态发送）", file=sys.stderr)

        # 注入图片（合成 paste——Gemini 无 file input，drop 事件被信任检查拦截）
        for path in args.images:
            if not os.path.isfile(path):
                print(f"图片不存在，跳过: {path}", file=sys.stderr)
                continue
            b64, mime = prep_image(path)
            name = os.path.basename(path)
            js = (
                "(async function(){"
                "const bin = atob('" + b64 + "');"
                "const arr = new Uint8Array(bin.length);"
                "for (let i=0;i<bin.length;i++) arr[i]=bin.charCodeAt(i);"
                "const dt = new DataTransfer();"
                "dt.items.add(new File([arr], '" + name + "', {type:'" + mime + "'}));"
                "const target = document.querySelector('rich-textarea div[contenteditable=true]');"
                "if (!target) return 'no editor';"
                "target.focus();"
                "target.dispatchEvent(new ClipboardEvent('paste', {bubbles:true, cancelable:true, clipboardData: dt}));"
                "return 'pasted';"
                "})()"
            )
            await send("Runtime.evaluate",
                       {"expression": js, "returnByValue": True, "awaitPromise": True})
            r = await call("Runtime.evaluate", {"expression": "1"}, timeout=0.5)  # 节拍
            await drain(1.2)
            print(f"[2] 已粘贴 {name}")
        blob = await evaluate(
            "(function(){let n=0;document.querySelectorAll('img').forEach(i=>{"
            "if((i.src||'').startsWith('blob:')) n++;}); return n;})()")
        blob = int(blob) if str(blob).isdigit() else 0
        if args.images and blob == 0:
            print("警告：未见附件预览（blob 图为 0）——图片可能没传上。", file=sys.stderr)
            if not args.text_only_ok:
                return 1
        else:
            print(f"[3] 附件预览 ×{blob}")

        # 输入提示词并发送
        prompt_js = json.dumps(args.prompt)
        r = await evaluate("(function(){"
                           "const el = document.querySelector('rich-textarea div[contenteditable=true]');"
                           "if (!el) return 'no editor'; el.focus();"
                           f"document.execCommand('insertText', false, {prompt_js});"
                           "return 'typed ' + (el.textContent||'').length; })()")
        print(f"[4] 提示词: {r}")
        await drain(1.0)
        sent = await evaluate("(function(){"
                              "for (const b of document.querySelectorAll('button')) {"
                              " const l = b.getAttribute('aria-label')||'';"
                              " if (/发送|Send/.test(l) && b.getBoundingClientRect().width > 0)"
                              " { b.click(); return 'sent'; } } return 'no send button'; })()")
        print(f"[5] 发送: {sent}")

        # 轮询回答稳定
        baseline = await evaluate("document.body.innerText.length")
        last = int(baseline) if str(baseline).isdigit() else 0
        stable = 0
        for i in range(int(args.wait * 0.5)):
            await drain(2.0)
            now = await evaluate("document.body.innerText.length")
            now = int(now) if str(now).isdigit() else last
            stable = stable + 1 if now == last else 0
            last = now
            if stable >= 6 and i > 10:
                break
        print(f"[6] 回答趋于稳定（页面文本 {last} 字符）")

        answer = await evaluate(
            "(function(){"
            "const blocks = document.querySelectorAll('message-content, .model-response-text');"
            "return blocks.length ? blocks[blocks.length-1].innerText : '<no answer>'; })()")
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(answer)
        print("=" * 28 + " GEMINI 回答 " + "=" * 28)
        print(answer[:6000])
        answer_saved = answer != "<no answer>"

    if args.close:
        http_put_json("GET", f"/json/close/{tab_id}")
    return 0 if answer_saved else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="通过 Brave 已登录 Gemini 上传图片并提问")
    parser.add_argument("--images", nargs="*", default=[], help="截图路径（1~6 张）")
    parser.add_argument("--prompt", default="", help="提示词文本")
    parser.add_argument("--prompt-file", help="从文件读提示词")
    parser.add_argument("--out", default="/tmp/gemini-answer.txt", help="回答存档路径")
    parser.add_argument("--tab", help="复用已有标签 id（默认新建）")
    parser.add_argument("--close", action="store_true", help="结束后关闭标签")
    parser.add_argument("--wait", type=float, default=240, help="回答最长等待秒数")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Gemini 模式/模型名（默认 Hydrogen）")
    parser.add_argument("--thinking", default=DEFAULT_THINKING, help="思考等级：低/中/高（默认 高）")
    parser.add_argument("--text-only-ok", action="store_true",
                        help="图片上传失败时仍发送纯文本提问")
    args = parser.parse_args()
    if args.prompt_file:
        args.prompt = open(args.prompt_file, encoding="utf-8").read().strip()
    if not args.prompt and not args.images:
        print("需要 --prompt / --prompt-file / --images 至少其一", file=sys.stderr)
        return 2
    if args.prompt and not args.prompt.strip():
        print("提示词为空", file=sys.stderr)
        return 2
    missing = [p for p in args.images if not os.path.isfile(p)]
    if missing:
        print(f"图片不存在，先修正再调用（避免留下空标签）: {missing}", file=sys.stderr)
        return 2
    if len(args.images) > 6:
        print("--images 最多 6 张", file=sys.stderr)
        return 2
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    import asyncio
    sys.exit(main())
