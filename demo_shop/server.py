"""
ShopEasy demo website with a chat box (the app under test for Pramaan v0.2).

The page talks to this small server, and the server asks the local chatbot
(llama3.2 via Ollama) using the same system prompt as the experiments.
Only the Python standard library is used, so nothing needs to be installed.

How to run (from the main pramaan-ai folder, with Ollama running):
    python demo_shop/server.py
Then open http://localhost:8000 in your browser.
"""

import json
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
PROMPT_FILE = HERE.parent / "evals" / "prompt-v2.txt"
OLLAMA_URL = "http://localhost:11434/api/chat"
CHATBOT_MODEL = "llama3.2"
PORT = 8000


def ask_chatbot(question):
    """Send the customer's question to the local chatbot and return its reply."""
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{{question}}", question)
    body = json.dumps({
        "model": CHATBOT_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    }).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=body,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["message"]["content"]


class ShopEasyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Serve the shop page."""
        if self.path in ("/", "/index.html"):
            page = (HERE / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page)
        else:
            self.send_error(404)

    def do_POST(self):
        """Receive a chat message from the page and return the chatbot's reply."""
        if self.path != "/chat":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        question = json.loads(self.rfile.read(length)).get("message", "")
        try:
            reply = ask_chatbot(question)
        except Exception:
            reply = "Sorry, the assistant is not available right now. Is Ollama running?"
        data = json.dumps({"reply": reply}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"ShopEasy demo shop running at http://localhost:{PORT}")
    print("Press Ctrl + C to stop.")
    ThreadingHTTPServer(("localhost", PORT), ShopEasyHandler).serve_forever()