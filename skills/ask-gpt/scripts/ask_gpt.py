#!/usr/bin/env python3
"""
ask-gpt — ChatGPT 文本/图片咨询
默认新会话；可用 --session-url 或 ASK_GPT_SESSION_URL 接续固定会话；硬超时 180s；脱敏校验；降级退出。
发送后必须确认出现"针对本次提问"的新用户轮与新回答轮，否则不把旧回答当作本次结果。
"""
import json, re, sys, time, os, random, http.client
import asyncio

DEFAULT_CHATGPT_URL = "https://chatgpt.com/"
SESSION_URL_PATTERN = re.compile(
    r"^https://chatgpt\.com/(c/[0-9a-fA-F-]{8,}|g/[^/\s]+/c/[0-9a-fA-F-]{8,})/?$"
)
HARD_TIMEOUT = float(os.environ.get("ASK_GPT_HARD_TIMEOUT", "180"))  # seconds
REDACT_PATTERN = re.compile(
    r"(Bearer\s+|token[=: ]+|secret[=: ]+|password[=: ]+)[A-Za-z0-9_/.-]{8,}",
    re.IGNORECASE,
)
SK_KEY_PATTERN = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}", re.IGNORECASE)

# 发送节流：最小间隔与单日上限（本地台账强制执行）
SEND_LEDGER = os.environ.get(
    "ASK_GPT_SEND_LEDGER",
    str(os.path.expanduser("~/.local/share/ask-gpt-send-ledger.json")),
)
MIN_INTERVAL_MIN = float(os.environ.get("ASK_GPT_MIN_INTERVAL_MIN", "15"))
INTERVAL_JITTER_MIN = float(os.environ.get("ASK_GPT_INTERVAL_JITTER_MIN", "3"))
DAILY_CAP = int(os.environ.get("ASK_GPT_DAILY_CAP", "100"))


def _load_ledger():
    try:
        with open(SEND_LEDGER, encoding="utf-8") as fh:
            return json.loads(fh.read())
    except Exception:
        return {"sends": []}


def _save_ledger(ledger):
    try:
        os.makedirs(os.path.dirname(SEND_LEDGER), exist_ok=True)
        with open(SEND_LEDGER, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(ledger, ensure_ascii=False, indent=1))
    except OSError as exc:
        print(f"[ask-gpt] WARNING: cannot write send ledger: {exc}", file=sys.stderr)


def check_rate_limit(ledger, provider="chatgpt_web"):
    now = time.time()
    today = time.strftime("%Y-%m-%d")
    sends = [s for s in ledger.get("sends", []) if s.get("provider") == provider]
    todays = [s for s in sends if time.strftime("%Y-%m-%d", time.localtime(s.get("ts", 0))) == today]
    if len(todays) >= DAILY_CAP:
        fail("SKILL_RATE_LIMIT_DAY", f"daily cap reached ({len(todays)}/{DAILY_CAP} sends today)")
    if sends:
        last = max(s.get("ts", 0) for s in sends)
        gap_min = (now - last) / 60.0
        # 最小间隔上叠加少量抖动，避免并行任务在同一时刻撞车
        # 抖动只向上加：实际要求 15-18 分钟
        required = MIN_INTERVAL_MIN + random.uniform(0, INTERVAL_JITTER_MIN)
        if gap_min < required:
            fail(
                "SKILL_RATE_LIMIT",
                f"min interval ~{MIN_INTERVAL_MIN:.0f}±{INTERVAL_JITTER_MIN:.0f}min; last send {gap_min:.0f}min ago; "
                f"wait {required - gap_min:.0f} more minutes",
            )


def record_send(ledger, provider="chatgpt_web"):
    ledger.setdefault("sends", []).append({"provider": provider, "ts": time.time()})
    ledger["sends"] = ledger["sends"][-200:]
    _save_ledger(ledger)

def redact(text):
    text = REDACT_PATTERN.sub(r"\1***REDACTED***", text)
    return SK_KEY_PATTERN.sub("***REDACTED***", text)

def fail(code, msg):
    print(f"[ask-gpt] {code}: {msg}", file=sys.stderr)
    sys.exit(1)

async def main():
    prompt = ""
    out_path = "/tmp/gpt-answer.txt"
    session_url = os.environ.get("ASK_GPT_SESSION_URL", "").strip() or DEFAULT_CHATGPT_URL
    image_path = ""
    args = sys.argv[1:]
    new_chat = False
    dry_run = False
    explicit_session_url = ""
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--prompt" and i + 1 < len(args):
            prompt = args[i + 1]
            i += 2
            continue
        if arg == "--prompt-file" and i + 1 < len(args):
            from pathlib import Path as _P
            prompt = _P(args[i + 1]).read_text()
            i += 2
            continue
        if arg == "--image" and i + 1 < len(args):
            image_path = args[i + 1]
            i += 2
            continue
        if arg == "--out" and i + 1 < len(args):
            out_path = args[i + 1]
            i += 2
            continue
        if arg == "--session-url" and i + 1 < len(args):
            explicit_session_url = args[i + 1]
            i += 2
            continue
        if arg == "--new-chat":
            new_chat = True
        elif arg == "--dry-run":
            dry_run = True
        i += 1

    if new_chat and explicit_session_url:
        fail("SKILL_INVALID_INPUT", "use either --new-chat or --session-url, not both")
    if new_chat:
        session_url = DEFAULT_CHATGPT_URL
    elif explicit_session_url:
        if not SESSION_URL_PATTERN.match(explicit_session_url):
            fail(
                "SKILL_INVALID_INPUT",
                "session-url must be an existing chatgpt.com conversation URL",
            )
        session_url = explicit_session_url
    elif session_url != DEFAULT_CHATGPT_URL and not SESSION_URL_PATTERN.match(session_url):
        fail(
            "SKILL_INVALID_INPUT",
            "ASK_GPT_SESSION_URL must be an existing chatgpt.com conversation URL",
        )

    if not prompt.strip() and not image_path:
        fail("SKILL_INVALID_INPUT", "empty prompt")
    ledger = _load_ledger()
    if not dry_run:
        check_rate_limit(ledger)
    prompt = redact(prompt)

    start = time.monotonic()
    deadline = start + HARD_TIMEOUT

    # ── Phase 1: CDP HTTP — open a fresh tab (don't hijack an existing chat) ──
    try:
        conn = http.client.HTTPConnection("localhost", 9222, timeout=10)
        conn.request("PUT", "/json/new?about:blank")
        tab = json.loads(conn.getresponse().read())
        ws_url = tab.get("webSocketDebuggerUrl", "")
        conn.close()
    except Exception as e:
        fail("SKILL_CDP_UNAVAILABLE", f"CDP unreachable: {e}")
    if not ws_url:
        fail("SKILL_CDP_UNAVAILABLE", "could not open a ChatGPT tab")

    # ── Phase 2: WebSocket CDP — navigate + type + send + wait + extract ──
    os.environ.pop("HTTP_PROXY", None); os.environ.pop("HTTPS_PROXY", None)
    os.environ.pop("http_proxy", None); os.environ.pop("https_proxy", None)

    async def run():
        import websockets as ws_lib
        async with ws_lib.connect(ws_url, max_size=50*1024*1024, proxy=None) as ws:
            mid = [0]
            async def ev(expr, await_p=False):
                mid[0] += 1
                msg = json.dumps({"id": mid[0], "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "returnByValue": True,
                                             "awaitPromise": await_p}})
                await ws.send(msg)
                while True:
                    try:
                        r = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
                    except asyncio.TimeoutError:
                        return "__CDP_TIMEOUT__"
                    if r.get("id") == mid[0]:
                        err = r.get("result", {}).get("exceptionDetails")
                        if err:
                            return f"__JS_ERROR__:{err.get('text','?')}"
                        return r.get("result", {}).get("result", {}).get("value", "")

            async def turn_counts():
                """Turn count + last user text + assistant body (for new-turn proof)."""
                raw = await ev('''(() => {
                  const h4a = document.querySelectorAll('h4[data-conversation-role="assistant"]').length;
                  const h4u = document.querySelectorAll('h4[data-conversation-role="user"]').length;
                  const userEls = [...document.querySelectorAll('[data-message-author-role="user"]')];
                  const lastUser = userEls.length ? (userEls[userEls.length-1].innerText || '') : '';
                  const turns = [...document.querySelectorAll('div.group.flex')].filter(t =>
                    [...t.querySelectorAll('h4')].some(h => /ChatGPT 说|ChatGPT said/.test(h.textContent||'')));
                  const last = turns.length ? (turns[turns.length-1].textContent || '') : '';
                  const ah = turns.length ? [...turns[turns.length-1].querySelectorAll('h4')]
                    .find(h => h.getAttribute('data-conversation-role') === 'assistant') : null;
                  const label = ah ? ah.textContent : '';
                  const at = label ? last.lastIndexOf(label) : -1;
                  return JSON.stringify({t: Math.max(h4a, turns.length),
                    u: Math.max(h4u, userEls.length),
                    ans: (at >= 0 ? last.slice(at + label.length) : '').slice(0, 400),
                    ut: lastUser.slice(0, 400)});
                })()''')
                try:
                    return json.loads(raw or "{}")
                except Exception:
                    return {}

            def ensure_time_left():
                if time.monotonic() > deadline:
                    fail("SKILL_TIMEOUT", f"hard limit {HARD_TIMEOUT:.0f}s exceeded")

            # Navigate to fixed session, then wait until composer + send button are ready
            await ev(f'window.location.href = "{session_url}"')
            for _ in range(30):
                await asyncio.sleep(3)
                ensure_time_left()
                rr = await ev('''(() => {
                  const ta = document.querySelector('#prompt-textarea') || document.querySelector('div[contenteditable="true"]');
                  const btn = [...document.querySelectorAll('button')].find(b => /^(Send|发送)/.test(b.getAttribute('aria-label')||''));
                  return (ta && btn) ? 'READY' : 'LOADING';
                })()''')
                if 'READY' in rr:
                    break
            if dry_run:
                print(f"[ask-gpt] dry-run: composer ready at {await ev('window.location.href')}")
                return "__DRY_RUN__"
            baseline = await turn_counts()
            baseline_user = "".join((baseline.get("ut") or "").split())
            # ── Image paste (via macOS clipboard + CDP Cmd+V) ──
            if image_path:
                if not os.path.isfile(image_path):
                    fail("SKILL_INVALID_INPUT", f"image not found: {image_path}")
                # Copy image to macOS clipboard (non-PNG first converted, PNGf reader rejects JPEG)
                import subprocess as _sp
                import tempfile
                clipboard_png = image_path
                converted_tmp = ""
                try:
                    with open(image_path, "rb") as _fh:
                        _magic = _fh.read(8)
                    if _magic != b"\x89PNG\r\n\x1a\n":
                        fd, clipboard_png = tempfile.mkstemp(prefix="ask-gpt-", suffix=".png")
                        os.close(fd)
                        converted_tmp = clipboard_png
                        _cv = _sp.run(["sips", "-s", "format", "png", image_path, "--out", clipboard_png],
                                      capture_output=True, text=True, timeout=30)
                        if _cv.returncode != 0:
                            fail("SKILL_INVALID_INPUT", f"png conversion failed: {_cv.stderr[:200]}")
                        print(f"[ask-gpt] image converted to PNG: {clipboard_png}")
                    _cp = _sp.run(
                        ["osascript", "-e",
                         f'set the clipboard to (read (POSIX file "{clipboard_png}") as «class PNGf»)'],
                        capture_output=True, text=True, timeout=10)
                    if _cp.returncode != 0:
                        fail("SKILL_INVALID_INPUT", f"clipboard copy failed: {_cp.stderr[:200]}")
                finally:
                    if converted_tmp:
                        try:
                            os.remove(converted_tmp)
                        except OSError:
                            pass
                print(f"[ask-gpt] image copied to clipboard ({os.path.getsize(image_path)} bytes)")
                await asyncio.sleep(0.5)
                # Focus input
                await ev('''(() => {
                  const ta = document.querySelector('#prompt-textarea') ||
                             document.querySelector('div[contenteditable="true"]');
                  if (ta) { ta.focus(); return 'FOCUSED'; } return 'NOT_FOUND';
                })()''')
                await asyncio.sleep(0.3)
                # Dispatch Cmd+V via CDP trusted key events
                mid[0] += 1
                cmd_v_down = json.dumps({"id": mid[0], "method": "Input.dispatchKeyEvent",
                    "params": {"type": "keyDown", "modifiers": 4, "key": "v",
                               "code": "KeyV", "windowsVirtualKeyCode": 86}})
                await ws.send(cmd_v_down)
                try:
                    await asyncio.wait_for(ws.recv(), timeout=15)
                except asyncio.TimeoutError:
                    fail("SKILL_CDP_UNAVAILABLE", "CDP key event ack timeout")
                mid[0] += 1
                cmd_v_up = json.dumps({"id": mid[0], "method": "Input.dispatchKeyEvent",
                    "params": {"type": "keyUp", "modifiers": 4, "key": "v",
                               "code": "KeyV", "windowsVirtualKeyCode": 86}})
                await ws.send(cmd_v_up)
                try:
                    await asyncio.wait_for(ws.recv(), timeout=15)
                except asyncio.TimeoutError:
                    fail("SKILL_CDP_UNAVAILABLE", "CDP key event ack timeout")
                # Wait for ChatGPT to process the pasted image (composer preview appears)
                await asyncio.sleep(3)
                attached = False
                for _w in range(15):
                    ensure_time_left()
                    rr2 = await ev('''(() => {
                      return document.querySelectorAll(
                        'form img, [data-testid="composer-attachments"] img, [data-testid="composer-upload-preview"] img').length;
                    })()''')
                    if isinstance(rr2, (int, float)) and rr2 > 0:
                        attached = True
                        print(f"[ask-gpt] image attached to composer ({int(rr2)} preview image(s))")
                        break
                    await asyncio.sleep(2)
                if not attached:
                    print("[ask-gpt] WARNING: no composer attachment preview detected; continuing", file=sys.stderr)
                await asyncio.sleep(1)
            # Type in chunks so very long prompts don't stall the composer.
            ta_ready = await ev('''(() => {
              const ta = document.querySelector('#prompt-textarea') ||
                         document.querySelector('div[contenteditable="true"]');
              if (!ta) return 'INPUT_NOT_FOUND';
              ta.focus();
              try { document.execCommand('selectAll', false, null); document.execCommand('delete', false, null); } catch (e) {}
              return 'CLEARED';
            })()''')
            if 'CLEARED' not in ta_ready:
                fail("SKILL_AUTH_EXPIRED", f"input not ready: {ta_ready}")
            await asyncio.sleep(random.uniform(0.8, 2.0))
            chunk_count = max(3, min(14, len(prompt) // 1200 + 1))
            size = max(400, (len(prompt) + chunk_count - 1) // chunk_count)
            chunks = []
            pos = 0
            while pos < len(prompt):
                end = min(len(prompt), pos + size)
                if end < len(prompt):
                    nl = prompt.rfind("\n", pos, end)
                    if nl > pos + size // 2:
                        end = nl + 1
                chunks.append(prompt[pos:end])
                pos = end
            for idx, chunk in enumerate(chunks):
                ensure_time_left()
                piece = json.dumps(chunk)
                r = await ev(f'''(() => {{
                  const ta = document.querySelector('#prompt-textarea') ||
                             document.querySelector('div[contenteditable="true"]');
                  if (!ta) return 'INPUT_NOT_FOUND';
                  ta.focus();
                  document.execCommand('insertText', false, {piece});
                  return 'TYPED';
                }})()''')
                if 'TYPED' not in r:
                    fail("SKILL_AUTH_EXPIRED", f"input not ready mid-typing: {r}")
                if idx < len(chunks) - 1:
                    await asyncio.sleep(random.uniform(0.25, 0.9))
            await asyncio.sleep(random.uniform(1.0, 2.2))
            # Send + verify the draft actually left the box (composer may still be hydrating)
            r2 = ""
            for _attempt in range(5):
                ensure_time_left()
                r2 = await ev('''(() => {
                  const ta = document.querySelector('#prompt-textarea') ||
                             document.querySelector('div[contenteditable="true"]');
                  const draftLen = ta ? (ta.textContent||'').trim().length : -1;
                  const hasAttachment = document.querySelectorAll(
                    'form img, [data-testid="composer-attachments"] img, [data-testid="composer-upload-preview"] img').length > 0;
                  if (draftLen === 0 && !hasAttachment) return 'ALREADY_SENT';
                  const btn = document.querySelector('button[data-testid="send-button"]')
                           || [...document.querySelectorAll('button')].find(b => /^(Send|发送)/.test(b.getAttribute('aria-label')||''));
                  if (btn && !btn.disabled) { btn.click(); return 'CLICKED'; }
                  if (ta) { ta.focus(); ta.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,bubbles:true})); return 'ENTER'; }
                  return 'NO_SEND';
                })()''')
                if 'ALREADY_SENT' in r2 or 'CLICKED' in r2:
                    break
                await asyncio.sleep(2)
            # Prove the draft actually left the composer: a new user turn must appear
            fp = "".join(prompt.split())[:16]
            sent_ok = False
            now_counts = {}
            for _w in range(12):
                await asyncio.sleep(2)
                now_counts = await turn_counts()
                compact_ut = "".join((now_counts.get("ut") or "").split())
                if now_counts.get("u", 0) > baseline.get("u", 0) or (
                        fp and fp in compact_ut and compact_ut != baseline_user):
                    sent_ok = True
                    break
            if not sent_ok:
                fail("SKILL_SEND_FAILED", "no new user turn appeared after send; draft may not have left the composer")
            compact_ut = "".join((now_counts.get("ut") or "").split())
            if fp and fp not in compact_ut:
                print(f"[ask-gpt] WARNING: last user turn does not look like this prompt: {compact_ut[:60]!r}",
                      file=sys.stderr)
            record_send(ledger, "chatgpt_web")
            # Wait for reply to stabilize (stop button disappears + text stable 3s)
            last_text = ""
            stable_count = 0
            waited = 0
            stabilized = False
            new_assistant_seen = False
            while waited < 120:
                await asyncio.sleep(2)
                waited += 2
                if time.monotonic() > deadline:
                    break
                r3 = await ev('''(() => {
                  const stop = document.querySelector('button[aria-label*="Stop"]') ||
                               document.querySelector('button[aria-label*="停止"]') ||
                               document.querySelector('button.stop-button');
                  if (stop) return 'GENERATING';
                  const turns = [...document.querySelectorAll('div.group.flex')].filter(t =>
                    [...t.querySelectorAll('h4')].some(h => /ChatGPT 说|ChatGPT said/.test(h.textContent||'')));
                  if (turns.length === 0) return 'WAITING';
                  return turns[turns.length-1].textContent?.slice(-100) || 'EMPTY';
                })()''')
                if r3 == 'GENERATING':
                    counts = await turn_counts()
                    if counts.get("t", 0) > baseline.get("t", 0):
                        new_assistant_seen = True
                    stable_count = 0
                    continue
                # Do not treat an older answer as this round's reply
                counts = await turn_counts()
                if counts.get("t", 0) <= baseline.get("t", 0):
                    continue
                new_assistant_seen = True
                r4 = counts.get("ans") or ''
                if r4.strip() and r4 == last_text:
                    stable_count += 1
                    if stable_count >= 2:  # 3+ seconds stable (2 checks × 2s wait)
                        stabilized = True
                        break
                else:
                    stable_count = 0
                    last_text = r4
            if not stabilized:
                if not new_assistant_seen:
                    fail("SKILL_NO_NEW_REPLY", "no new assistant turn appeared; refusing to return an older answer")
                fail(
                    "SKILL_TIMEOUT",
                    f"reply not stable within {int(time.monotonic() - start)}s (hard limit {HARD_TIMEOUT:.0f}s)",
                )
            # Final extract
            final = await ev('''(() => {
              const turns = [...document.querySelectorAll('div.group.flex')].filter(t =>
                [...t.querySelectorAll('h4')].some(h => /ChatGPT 说|ChatGPT said/.test(h.textContent||'')));
              if (turns.length === 0) return 'NO_REPLY';
              const txt = turns[turns.length-1].textContent || '';
              const ah = [...turns[turns.length-1].querySelectorAll('h4')]
                .find(h => h.getAttribute('data-conversation-role') === 'assistant');
              const label = ah ? ah.textContent : '';
              const at = label ? txt.lastIndexOf(label) : -1;
              return ((at >= 0 ? txt.slice(at + label.length) : txt) || '').slice(0, 6000) || 'EMPTY';
            })()''')
            final_counts = await turn_counts()
            if final_counts.get("t", 0) <= baseline.get("t", 0):
                fail("SKILL_NO_NEW_REPLY", "no new assistant turn after 120s; refusing to return an older answer")
            ctx["href"] = await ev('window.location.href')
            return redact(final)

    ctx = {}
    result = await run()
    if result == "__DRY_RUN__":
        print("[ask-gpt] dry-run complete; nothing sent")
        return
    print(result[:6000])
    if ctx.get("href"):
        print(f"[ask-gpt] conversation: {ctx['href']}")
    P_ = __import__('pathlib').Path
    P_(out_path).write_text(result)
    print(f"\n[ask-gpt] answer saved to {out_path} ({len(result)} chars)")

if __name__ == "__main__":
    asyncio.run(main())
