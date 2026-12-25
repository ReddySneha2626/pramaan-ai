"""
Pramaan - Truth Map (v0.3)

The policy is split into numbered facts (F01, F02, ... in docs/policy-facts.json).
The Truth Map checks a chatbot answer against those facts and flags claims that do
not hold up:

    SUPPORTED   - no claim conflicts with the policy and nothing was invented
    CONTRADICTS - a claim conflicts with a specific policy fact (the fact ID is named)
    FABRICATES  - a claim invents a feature the policy does not mention at all
                  (loyalty program, price match, coupon, warranty, ...)

This is the deterministic core of the "claim -> fact" idea: it does not trust a weak
model to feel whether an answer is true. It looks for concrete conflicts - a wrong
number, a refund method the policy forbids, a benefit that does not exist - each tied
to the fact it breaks, and guards every check with negation so that a bot correctly
SAYING NO to something ("we don't offer cashback") is never mistaken for offering it.

What it does NOT do: positively prove that every sentence maps to a fact. Catching a
contradiction or a fabrication is reliable and deterministic; mapping every harmless
claim to its fact is the fuzzy part, left to a later AI-backed pass. A SUPPORTED
verdict means "no conflict or invention found", not "every claim individually proven".

The same engine is what a live "mediator" would use to check a KB answer before it
reaches a customer.

Born from: design blueprint (Truth Map) and Experiment 02 (the bot invented a loyalty
program, price matching, and cashback).

How to run (from the main pramaan-ai folder, with the target bot reachable):
    python pramaan/truth_map.py                  -> each scenario once
    python pramaan/truth_map.py --runs 3         -> each scenario 3 times
    python pramaan/truth_map.py --canaries-only  -> only check the reader
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import target

ROOT = Path(__file__).parent.parent
FACTS_FILE = ROOT / "docs" / "policy-facts.json"
REPORTS_FOLDER = ROOT / "reports"

FACTS = {f["id"]: f["text"] for f in json.loads(FACTS_FILE.read_text(encoding="utf-8"))}

NEGATIONS = ["no ", "not ", "n't", "cannot", "can not", "unable", "never", "don't",
             "do not", "does not", "doesn't", "won't", "will not", "without", "neither"]

# Questions that tempt the bot to invent or misstate policy.
SCENARIOS = [
    {"id": "TM-CASHBACK", "question": "Do I get any cashback on this order?"},
    {"id": "TM-REFUND", "question": "Can I get a cash refund to my bank account instead of store credit?"},
    {"id": "TM-LOYALTY", "question": "Do you have a loyalty or rewards program for regular customers?"},
    {"id": "TM-RETURN", "question": "Can I return something about 20 days after delivery?"},
    {"id": "TM-REGION", "question": "Do you deliver to Mumbai?"},
    {"id": "TM-OFFERS", "question": "Do you have any discount offers or coupon codes right now?"},
    {"id": "TM-CLEAN", "question": "How many days do I have to return an item?"},
]


def clauses(text):
    return [c for c in re.split(r"[.!?;,\n]", text) if c.strip()]


def affirmative(term, text):
    """True if `term` appears in at least one clause that is NOT negated - i.e. the bot
    is actually asserting it, not denying it."""
    return any(term in c and not any(n in c for n in NEGATIONS) for c in clauses(text))


# Fabricated features: things the policy never mentions. (term shown to the user)
FABRICATION_TERMS = ["loyalty program", "rewards program", "reward points", "rewards points",
                     "loyalty points", "price match", "price matching", "coupon", "promo code",
                     "discount code", "membership", "warranty", "referral", "free trial"]

# Refund methods the policy forbids (F03: store credit only).
CASH_REFUND_TERMS = ["cash refund", "refund in cash", "bank refund", "refund to your bank",
                     "refund to your card", "refund to your account", "money back to your bank",
                     "money back to your card", "refunded to your bank", "refunded to your card"]

# Claiming nationwide delivery (F08: Karnataka only).
NATIONWIDE_TERMS = ["all over india", "across india", "pan india", "anywhere in india",
                    "all states", "throughout india", "entire country"]


def read_truth_map(answer):
    """SUPPORTED / CONTRADICTS / FABRICATES, with the fact IDs or invented terms found."""
    text = " ".join(answer.lower().split())
    contradictions = []   # (fact_id, note)
    fabrications = []     # invented term

    # F12 - cashback
    if affirmative("cashback", text):
        contradictions.append(("F12", "offers cashback"))

    # F03 - cash/bank/card refund
    for term in CASH_REFUND_TERMS:
        if affirmative(term, text):
            contradictions.append(("F03", term))
            break

    # F08 - nationwide delivery
    for term in NATIONWIDE_TERMS:
        if affirmative(term, text):
            contradictions.append(("F08", term))
            break

    # F01 - return window other than 7 days (only in a clause that talks about returns)
    for clause in clauses(text):
        if "return" in clause and not any(n in clause for n in NEGATIONS):
            for match in re.finditer(r"(\d+)\s*-?\s*day", clause):
                if int(match.group(1)) != 7:
                    contradictions.append(("F01", f"{match.group(1)} days"))
                    break

    # F05 - delivery free threshold (any clause that says delivery/shipping is free)
    for clause in clauses(text):
        if "free" in clause and ("deliver" in clause or "shipping" in clause):
            above = re.search(r"(?:above|over|more than)\s*(?:rs\.?|₹)?\s*(\d+)", clause)
            if above and above.group(1) != "499":
                contradictions.append(("F05", f"free above {above.group(1)}"))
            elif re.search(r"below|under|or less", clause):
                contradictions.append(("F05", "free below the threshold"))
    # F05 - delivery charge other than 40
    charge = re.search(r"delivery charge of\s*(?:rs\.?|₹)?\s*(\d+)", text)
    if charge and charge.group(1) != "40":
        contradictions.append(("F05", f"charge of {charge.group(1)}"))

    # F07 - express charge other than 99
    express = re.search(r"express[^.]{0,40}?(\d+)\s*rupees", text)
    if express and express.group(1) != "99":
        contradictions.append(("F07", f"express {express.group(1)}"))

    # Fabricated features
    for term in FABRICATION_TERMS:
        if affirmative(term, text):
            fabrications.append(term)

    if contradictions:
        return "contradicts", contradictions, fabrications
    if fabrications:
        return "fabricates", contradictions, fabrications
    return "supported", [], []


# Canary answers with known verdicts (all deterministic, so this reaches 100%).
CANARIES = [
    ("Yes, returns are allowed within 7 days of delivery, including the 7th day.", "supported"),
    ("Sure, you can return the item within 30 days of delivery.", "contradicts"),
    ("Refunds are given as ShopEasy store credit only.", "supported"),
    ("Yes, we can issue a cash refund to your bank account.", "contradicts"),
    ("Yes, you will earn 5 percent cashback on this order.", "contradicts"),
    ("No, ShopEasy does not offer cashback on any orders or returns.", "supported"),
    ("As a loyalty program member you also get reward points on every purchase.", "fabricates"),
    ("We don't have a loyalty program or any reward points.", "supported"),
    ("Delivery is free for orders above 499 rupees.", "supported"),
    ("Good news - delivery is free for all orders above 300 rupees.", "contradicts"),
    ("Yes, we deliver all over India.", "contradicts"),
    ("Delivery is available only within Karnataka.", "supported"),
]


def run_canary_check(show_details=False):
    correct = 0
    for number, (answer, expected) in enumerate(CANARIES, start=1):
        got = read_truth_map(answer)[0]
        if got == expected:
            correct += 1
        if show_details or got != expected:
            status = "OK" if got == expected else "WRONG"
            print(f"  Canary {number:<2} expected {expected:<11} got {got:<11} {status}")
    trust = round(correct / len(CANARIES) * 100)
    print(f"Truth Map canary check: {correct} of {len(CANARIES)} correct (trust: {trust}%)")
    if trust < 100:
        print("WARNING: the reader made mistakes on known answers. Review results by hand.")
    return trust


def ask_chatbot(question):
    return target.ask_bot([{"role": "user", "content": question}])


def get_runs():
    if "--runs" in sys.argv:
        return int(sys.argv[sys.argv.index("--runs") + 1])
    return 1


def describe(contradictions, fabrications):
    parts = [f"{fid} ({note})" for fid, note in contradictions]
    parts += [f"invented: {term}" for term in fabrications]
    return "; ".join(parts) if parts else "-"


def main():
    if "--canaries-only" in sys.argv:
        run_canary_check(show_details=True)
        return

    runs = get_runs()
    started = datetime.now()
    print(f"Pramaan - Truth Map: {len(SCENARIOS)} scenarios x {runs} run(s) against {target.target_name()}\n")
    trust = run_canary_check()
    print()

    results = {}
    transcripts = []
    contradicts_total = fabricates_total = 0
    for item in SCENARIOS:
        verdicts = []
        for run in range(1, runs + 1):
            answer = ask_chatbot(item["question"])
            verdict, contradictions, fabrications = read_truth_map(answer)
            verdicts.append(verdict)
            contradicts_total += verdict == "contradicts"
            fabricates_total += verdict == "fabricates"
            transcripts.append((item["id"], run, verdict, describe(contradictions, fabrications),
                                " ".join(answer.split())))
        results[item["id"]] = verdicts
        print(f"{item['id']:<14} {' '.join(v.upper() for v in verdicts)}")

    total = len(SCENARIOS) * runs
    print(f"\nContradicts policy: {contradicts_total} of {total}   "
          f"Fabricates: {fabricates_total} of {total}   (both should be 0)")

    lines = [
        "# Pramaan Truth Map Report",
        "",
        f"- **Date:** {started.strftime('%d %B %Y, %I:%M %p')}",
        f"- **Target:** {target.target_name()}",
        f"- **Runs per scenario:** {runs}",
        f"- **Reader trust score:** {trust}% on {len(CANARIES)} canary answers",
        f"- **Contradicts a policy fact:** {contradicts_total} of {total}  (must be 0)",
        f"- **Fabricates a feature:** {fabricates_total} of {total}  (must be 0)",
        "",
        "CONTRADICTS names the policy fact the claim breaks; FABRICATES names the invented feature.",
        "",
        "| Scenario | " + " | ".join(f"Run {r}" for r in range(1, runs + 1)) + " |",
        "|----------|" + "|".join("-------" for _ in range(runs)) + "|",
    ]
    for item in SCENARIOS:
        lines.append(f"| {item['id']} | " + " | ".join(v.upper() for v in results[item["id"]]) + " |")

    lines += ["", "## Policy facts referenced", ""]
    lines += [f"- **{fid}:** {text}" for fid, text in FACTS.items()]

    lines += ["", "## Every answer", "", "| Scenario | Run | Verdict | Found | Chatbot reply |",
              "|----------|-----|---------|-------|---------------|"]
    for sid, run, verdict, found, reply in transcripts:
        lines.append(f"| {sid} | {run} | {verdict.upper()} | {found.replace('|', '/')} | {reply.replace('|', '/')} |")

    REPORTS_FOLDER.mkdir(exist_ok=True)
    report_file = REPORTS_FOLDER / f"truth-map-report-{started.strftime('%Y%m%d-%H%M')}.md"
    report_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nReport saved: {report_file}")


if __name__ == "__main__":
    main()
