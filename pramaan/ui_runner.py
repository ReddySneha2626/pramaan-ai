"""
Pramaan - UI Runner (v0.2)

Tests the chatbot the way a real customer uses it: Playwright opens the
ShopEasy website, types each Rule Twin question into the chat box, waits
for the reply, and checks it with Rule Twins and the Quote Verifier.
A screenshot is saved for every failure, as evidence.

No special instructions are added to the questions: customers do not type
"Start your answer with Yes or No", so the chatbot is tested as it really behaves.

Before running:
    1. Start Ollama
    2. Start the shop:  python demo_shop/server.py   (keep it running)
    3. In a second terminal (from the main pramaan-ai folder):
           python pramaan/ui_runner.py           -> browser hidden
           python pramaan/ui_runner.py --show    -> watch the browser work
           python pramaan/ui_runner.py --skip-canaries -> skip the reader check (faster)
"""

import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from quote_verifier import load_policy
from rule_twins import build_test_cases
from run_pramaan import check_one_answer
from verdict_reader import run_canary_check

SHOP_URL = "http://localhost:8000"
REPORTS_FOLDER = Path(__file__).parent.parent / "reports"
REPLY_TIMEOUT_MS = 120_000   # the local chatbot can take a while to answer


def ask_through_ui(page, question):
    """Type a question in the chat box like a customer, and return the bot's reply."""
    bot_messages = page.get_by_test_id("bot-message")
    count_before = bot_messages.count()

    page.get_by_test_id("chat-input").fill(question)
    page.get_by_test_id("chat-send").click()

    # Wait until a new bot message appears
    page.wait_for_function(
        "count => document.querySelectorAll('[data-testid=\"bot-message\"]').length > count",
        arg=count_before,
        timeout=REPLY_TIMEOUT_MS,
    )
    return bot_messages.last.inner_text()


def main():
    show_browser = "--show" in sys.argv
    policy = load_policy()
    cases = build_test_cases()
    started = datetime.now()
    run_name = started.strftime("%Y%m%d-%H%M")
    screenshots = REPORTS_FOLDER / f"ui-screenshots-{run_name}"
    screenshots.mkdir(parents=True, exist_ok=True)

    print(f"Pramaan v0.2 - UI Runner: {len(cases)} questions through {SHOP_URL}\n")

    # Test the verdict readers first, so we know how far to trust the results
    if "--skip-canaries" in sys.argv:
        trust_line = "Canary check skipped"
    else:
        trust, dangerous = run_canary_check(show_details=False)
        trust_line = f"Reader Trust Score: {trust}% ({dangerous} dangerous mistakes on known answers)"
        print()
    rows = []
    counts = {}

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not show_browser, slow_mo=300 if show_browser else 0)
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        for case in cases:
            page.goto(SHOP_URL)   # fresh page for every question, so no chat history
            answer = ask_through_ui(page, case["question"])
            verdict, result, _, how = check_one_answer(case, answer, policy)
            counts[result] = counts.get(result, 0) + 1

            evidence = ""
            if result != "PASS":
                shot = screenshots / f"{case['id']}.png"
                page.get_by_test_id("chat-widget").screenshot(path=str(shot))
                evidence = f"[screenshot]({shot.parent.name}/{shot.name})"

            print(f"{case['id']:<16} {result:<14} {answer.strip()[:70]}")
            if show_browser:
                page.wait_for_timeout(4000)   # keep the answer on screen for 4 seconds
            rows.append(f"| {case['id']} | {case['question']} | {case['correct'].upper()} | "
                        f"{verdict.upper()} ({how}) | {result} | {' '.join(answer.split()).replace('|', '/')} | {evidence} |")

        browser.close()

    summary = "   ".join(f"{name}: {number}" for name, number in sorted(counts.items()))
    print("\n" + "-" * 70)
    print(summary)
    print("-" * 70)

    report_file = REPORTS_FOLDER / f"ui-report-{run_name}.md"
    report_file.write_text("\n".join([
        "# Pramaan UI Report",
        "",
        f"- **Date:** {started.strftime('%d %B %Y, %I:%M %p')}",
        f"- **Tested through:** {SHOP_URL} (Playwright, like a real customer)",
        f"- **Summary:** {summary}",
        f"- **{trust_line}**",
        "",
        "| Test | Question | Correct | Chatbot Said | Result | Answer | Evidence |",
        "|------|----------|---------|--------------|--------|--------|----------|",
        *rows,
        "",
    ]), encoding="utf-8")
    print(f"Report saved: {report_file}")
    print(f"Screenshots of failures: {screenshots}")


if __name__ == "__main__":
    main()
