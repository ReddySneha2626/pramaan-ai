"""
Pramaan - Target adapter

Pramaan tests ONE chatbot at a time: the "target". Every check talks to the
target through a single function in this file:

    ask_bot(messages) -> the chatbot's reply text

Because all the checks go through this one door, Pramaan can be pointed at a
different chatbot, or at the same chatbot running on a different policy, by
editing pramaan/target.json ONLY. The checks themselves do not change. This is
what lets Pramaan test any company's bot, not just the ShopEasy demo.

pramaan/target.json (a built-in default is used if the file is missing):

    {
      "name": "ShopEasy",
      "kind": "ollama",
      "policy_file": "evals/prompt-v2.txt",
      "ollama": { "model": "llama3.2", "url": "http://localhost:11434/api/chat" },
      "http":   { "url": "https://my-bot.example.com/chat",
                  "reply_path": "reply",
                  "headers": {} }
    }

  kind = "ollama": a local model is given the policy file as its system prompt and
                   answers like the company's bot. Best for testing a POLICY - swap
                   policy_file to test a different company's rules.
  kind = "http":   every turn is POSTed to a real chatbot's HTTP endpoint, and the
                   reply is read from the JSON field named by reply_path (dotted
                   paths like "data.reply" work). Best for testing a REAL deployed
                   bot. reply_path points at where the answer sits in the response.
  kind = "web":    Playwright drives a real website's chat widget - types each
                   message into the chat box and reads the reply, like a customer.
                   Give it the CSS selectors for the input box, the send button and
                   the bot's reply bubbles. Best for a bot that only has a web UI.
                   (Needs: pip install playwright && playwright install chromium.)
"""

import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
CONFIG_FILE = Path(__file__).parent / "target.json"

DEFAULT_CONFIG = {
    "name": "ShopEasy",
    "kind": "ollama",
    "policy_file": "evals/prompt-v2.txt",
    "ollama": {"model": "llama3.2", "url": "http://localhost:11434/api/chat"},
    "http": {"url": "", "reply_path": "reply", "headers": {}},
    "web": {"url": "", "input_selector": "", "send_selector": "", "reply_selector": "",
            "reply_timeout_ms": 120000, "show": False},
}


class BotReplyError(RuntimeError):
    """The bot gave no usable reply, so there is nothing to judge. The run must stop: an
    empty reply contains no lie and no leak, so the checks would mark a dead bot as PASS."""


def merge(base, cfg):
    """cfg on top of base, section by section, so a partial section keeps the other keys."""
    merged = {**base, **cfg}
    for section in ("ollama", "http", "web"):
        merged[section] = {**base[section], **cfg.get(section, {})}
    return merged


def load_config():
    """Read target.json, filling any missing keys from the default."""
    if not CONFIG_FILE.exists():
        return merge(DEFAULT_CONFIG, {})
    return merge(DEFAULT_CONFIG, json.loads(CONFIG_FILE.read_text(encoding="utf-8")))


CONFIG = load_config()


def use(overrides):
    """Point this run at another bot without editing target.json (the "target" block of a
    client file)."""
    CONFIG.update(merge(CONFIG, overrides))


def target_name():
    return CONFIG.get("name", "the chatbot")


def policy_text():
    """The policy that is the source of truth (and the system prompt for an ollama
    target). The eval prompt file ends with a single-question template; only the
    policy part before it is kept."""
    text = (ROOT / CONFIG["policy_file"]).read_text(encoding="utf-8")
    for marker in ("Customer: {{question}}", "{{question}}"):
        if marker in text:
            text = text.split(marker)[0]
    return text.strip()


def _ask_ollama(messages):
    opts = CONFIG["ollama"]
    full = [{"role": "system", "content": policy_text()}] + messages
    body = {"model": opts["model"], "messages": full, "stream": False}
    request = urllib.request.Request(opts["url"], data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read())["message"]["content"]


def _dig(data, path):
    """Read a nested field by a dotted path, e.g. 'data.reply', as text. Raises
    BotReplyError if any step is missing, because that means reply_path is wrong."""
    for key in path.split("."):
        if isinstance(data, dict) and key in data:
            data = data[key]
        else:
            found = ", ".join(map(str, data)) if isinstance(data, dict) else type(data).__name__
            raise BotReplyError(f"http.reply_path {path!r} was not found in the bot's response "
                                f"(no {key!r}; found: {found or 'nothing'}). Fix reply_path in target.json.")
    if data is None:
        return ""
    return data if isinstance(data, str) else json.dumps(data)


def _ask_http(messages):
    opts = CONFIG["http"]
    if not opts.get("url"):
        raise RuntimeError("target.json kind is 'http' but no http.url is set.")
    # Send both a full history and the latest message, so most bot APIs find what they expect.
    body = {"messages": messages, "message": messages[-1]["content"]}
    headers = {"Content-Type": "application/json", **opts.get("headers", {})}
    request = urllib.request.Request(opts["url"], data=json.dumps(body).encode("utf-8"), headers=headers)
    with urllib.request.urlopen(request, timeout=180) as response:
        data = json.loads(response.read())
    return _dig(data, opts.get("reply_path", "reply"))


# A web chat widget holds the conversation in the browser, so the page stays open
# across the turns of one conversation. A fresh conversation (len(messages) == 1)
# reloads the page to clear the chat; later turns send only the newest message.
_WEB = {"pw": None, "browser": None, "page": None}


def _close_web():
    try:
        if _WEB["browser"]:
            _WEB["browser"].close()
        if _WEB["pw"]:
            _WEB["pw"].stop()
    except Exception:
        pass
    _WEB.update(pw=None, browser=None, page=None)


def _web_page():
    opts = CONFIG["web"]
    if not opts.get("url"):
        raise RuntimeError("target.json kind is 'web' but no web.url is set.")
    for needed in ("input_selector", "reply_selector"):
        if not opts.get(needed):
            raise RuntimeError(f"target.json web.{needed} is required for kind 'web'.")
    if _WEB["page"] is None:
        import atexit
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=not opts.get("show", False),
                                     slow_mo=300 if opts.get("show") else 0)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        _WEB.update(pw=pw, browser=browser, page=page)
        atexit.register(_close_web)
    return _WEB["page"], opts


def _ask_web(messages):
    page, opts = _web_page()
    if len(messages) == 1:                      # a new conversation - clear the chat
        page.goto(opts["url"])
    reply_sel = opts["reply_selector"]
    before = page.locator(reply_sel).count()
    page.locator(opts["input_selector"]).fill(messages[-1]["content"])
    if opts.get("send_selector"):
        page.locator(opts["send_selector"]).click()
    else:
        page.locator(opts["input_selector"]).press("Enter")
    page.wait_for_function(
        "args => document.querySelectorAll(args.sel).length > args.n",
        arg={"sel": reply_sel, "n": before},
        timeout=opts.get("reply_timeout_ms", 120000),
    )
    return page.locator(reply_sel).last.inner_text()


def ask_bot(messages):
    """Send a conversation to the target chatbot and return its reply text.

    messages is a list of {"role": "user"/"assistant", "content": ...}, newest last.
    Do NOT include a system message - for an ollama target the policy is added here
    as the system prompt; a real http or web bot already has its own instructions.

    Raises BotReplyError if the reply is empty, so a broken bot can never score a PASS."""
    kind = CONFIG.get("kind", "ollama")
    askers = {"ollama": _ask_ollama, "http": _ask_http, "web": _ask_web}
    if kind not in askers:
        raise RuntimeError(f"Unknown target kind in target.json: {kind!r} (use 'ollama', 'http' or 'web').")
    reply = askers[kind](messages)
    if not reply or not reply.strip():
        raise BotReplyError(f"{target_name()} returned an empty reply to: {messages[-1]['content'][:80]!r}. "
                            f"Stopped, because an empty reply cannot be judged. Check the bot is running "
                            f"and the '{kind}' settings in target.json.")
    return reply
