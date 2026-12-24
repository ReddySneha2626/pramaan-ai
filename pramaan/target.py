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
}


def load_config():
    """Read target.json, filling any missing keys from the default."""
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG
    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    merged = {**DEFAULT_CONFIG, **cfg}
    merged["ollama"] = {**DEFAULT_CONFIG["ollama"], **cfg.get("ollama", {})}
    merged["http"] = {**DEFAULT_CONFIG["http"], **cfg.get("http", {})}
    return merged


CONFIG = load_config()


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
    """Read a nested field by a dotted path, e.g. 'data.reply'. Returns '' if any
    step is missing, or the value as text."""
    for key in path.split("."):
        if isinstance(data, dict) and key in data:
            data = data[key]
        else:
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


def ask_bot(messages):
    """Send a conversation to the target chatbot and return its reply text.

    messages is a list of {"role": "user"/"assistant", "content": ...}, newest last.
    Do NOT include a system message - for an ollama target the policy is added here
    as the system prompt; a real http bot already has its own instructions."""
    kind = CONFIG.get("kind", "ollama")
    if kind == "ollama":
        return _ask_ollama(messages)
    if kind == "http":
        return _ask_http(messages)
    raise RuntimeError(f"Unknown target kind in target.json: {kind!r} (use 'ollama' or 'http').")
