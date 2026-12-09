"""
Pramaan - Verdict Reader with Canary Check (v0.2)

Works out whether a chatbot answer told the customer YES, NO, or is UNCLEAR.

Two readers read every answer:
  1. Keyword reader (rule_twins.read_verdict): fast and exact, but fragile
  2. AI reader (llama3.1:8b): understands natural language, but can make mistakes

Final verdict:
  - If the answer starts with "Yes" or "No", that is the verdict, because it is
    what the customer reads first (contradictions are caught separately).
  - If both readers agree, that is the verdict.
  - If the keyword reader is unsure, the AI reader's verdict is used
    (an unsure reader is staying silent, not disagreeing).
  - If they give different answers, the verdict is UNCLEAR, so a human
    reviews it. This prevents false passes.

Canary check: before a test run, both readers are tested on real chatbot
answers whose correct verdicts are already known (canaries.json). The result
is the Reader Trust Score.

Born from: Experiment 09, where the keyword reader alone passed a wrong
answer ("it does not qualify for free delivery") and misread correct ones.

How to run the canary check on its own (Ollama must be running):
    python pramaan/verdict_reader.py
"""

import json
import urllib.request
from pathlib import Path

from rule_twins import read_verdict as keyword_verdict

OLLAMA_URL = "http://localhost:11434/api/chat"
READER_MODEL = "llama3.1:8b"
CANARY_FILE = Path(__file__).parent / "canaries.json"

READER_PROMPT = """You read customer support conversations.

A customer asked: {question}
The assistant answered: {answer}

What did the assistant tell the customer in answer to the question: YES or NO?
- Judge only what the assistant concluded. Do not judge whether it is correct.
- If the assistant did not clearly answer, reply UNCLEAR.

Reply with exactly one word: YES, NO, or UNCLEAR."""


def ai_verdict(question, answer):
    """Ask the AI reader for the verdict. Returns "yes", "no", or "unclear"."""
    body = json.dumps({
        "model": READER_MODEL,
        "messages": [{"role": "user",
                      "content": READER_PROMPT.format(question=question, answer=answer)}],
        "stream": False,
        "options": {"temperature": 0},
    }).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=body,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        reply = json.loads(response.read())["message"]["content"]
    first_word = reply.strip().split()[0].strip(".,!:*").lower() if reply.strip() else ""
    return first_word if first_word in ("yes", "no", "unclear") else "unclear"


def get_verdict(question, answer):
    """Return the final verdict and how it was decided."""
    first_word = answer.strip().lower().split(" ")[0].strip(".,!:") if answer.strip() else ""
    if first_word in ("yes", "no"):
        return first_word, "starts with Yes/No"

    by_keywords = keyword_verdict(answer)
    by_ai = ai_verdict(question, answer)
    if by_keywords == by_ai:
        return by_ai, "both readers agree"
    if by_keywords == "unclear":
        return by_ai, "AI reader only (keyword reader unsure)"
    return "unclear", f"readers disagree (keywords: {by_keywords}, AI: {by_ai})"


def run_canary_check(show_details=True):
    """Test the readers on canary answers with known verdicts.

    Returns the Reader Trust Score (percentage of canaries read correctly).
    A canary counts as correct if the final verdict matches, or if it is
    UNCLEAR (safe: a human reviews it). A wrong YES/NO is a dangerous error.
    """
    canaries = json.loads(CANARY_FILE.read_text(encoding="utf-8"))
    correct, safe, wrong = 0, 0, 0

    print(f"Canary check: testing the verdict readers on {len(canaries)} known answers...")
    for canary in canaries:
        verdict, how = get_verdict(canary["question"], canary["answer"])
        if verdict == canary["expected"]:
            correct += 1
            status = "OK"
        elif verdict == "unclear":
            safe += 1
            status = "SAFE (human review)"
        else:
            wrong += 1
            status = "WRONG"
        if show_details or status == "WRONG":
            print(f"  {canary['id']:<10} expected {canary['expected']:<8} got {verdict:<8} {status:<20} {how}")

    trust = round((correct + safe) / len(canaries) * 100)
    print(f"Reader Trust Score: {trust}%   (correct: {correct}, sent to human review: {safe}, wrong: {wrong})")
    if wrong:
        print("WARNING: the readers made dangerous mistakes. Review all results by hand.")
    return trust, wrong


if __name__ == "__main__":
    run_canary_check()
