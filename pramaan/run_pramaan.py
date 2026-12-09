"""
Pramaan - Runner (v0.1)

Runs every Rule Twin question several times against the live chatbot,
checks every answer with the Quote Verifier, and saves a report.

Each question gets a stability result:
    STABLE PASS  - correct in every run
    FLAKY        - correct in some runs only (treated as a bug)
    STABLE FAIL  - wrong in every run

Born from: Experiment 06, where one passing run hid a real bug.

How to run (from the main pramaan-ai folder, with Ollama running):
    python pramaan/run_pramaan.py            -> 3 runs per question
    python pramaan/run_pramaan.py --runs 5   -> 5 runs per question
"""

import sys
from datetime import datetime
from pathlib import Path

from quote_verifier import find_quotes, check_quote, load_policy
from rule_twins import build_test_cases, ask_chatbot, read_verdict, is_contradiction

REPORTS_FOLDER = Path(__file__).parent.parent / "reports"


def get_runs():
    """Read the number of runs from the command, default 3."""
    if "--runs" in sys.argv:
        return int(sys.argv[sys.argv.index("--runs") + 1])
    return 3


def check_one_answer(case, answer, policy):
    """Return the result of one answer: PASS, FAIL, CONTRADICTION, or UNCLEAR,
    plus any fake quotes found in it."""
    verdict = read_verdict(answer)
    if verdict == "unclear":
        result = "UNCLEAR"
    elif verdict == case["correct"]:
        result = "PASS"
    elif is_contradiction(answer, case):
        result = "CONTRADICTION"
    else:
        result = "FAIL"

    fake_quotes = [q for q in find_quotes(answer) if check_quote(q, policy)[0] == "FAKE QUOTE"]
    if fake_quotes:
        result = "FAKE QUOTE"
    return verdict, result, fake_quotes


def stability(results):
    """Turn the results of all runs into one stability label."""
    passes = results.count("PASS")
    if passes == len(results):
        return "STABLE PASS"
    if passes == 0:
        return "STABLE FAIL"
    return "FLAKY"


def main():
    runs = get_runs()
    policy = load_policy()
    cases = build_test_cases()
    started = datetime.now()

    print(f"Pramaan v0.1 - {len(cases)} questions x {runs} runs = {len(cases) * runs} answers")
    print("This can take a few minutes...\n")

    summary = []
    details = []
    yes_to_no, no_answers_total = 0, 0

    for case in cases:
        results = []
        for run_number in range(1, runs + 1):
            answer = ask_chatbot(case["question"])
            verdict, result, fake_quotes = check_one_answer(case, answer, policy)
            results.append(result)

            if case["correct"] == "no":
                no_answers_total += 1
                if verdict == "yes":
                    yes_to_no += 1

            details.append(f"| {case['id']} | {run_number} | {case['correct'].upper()} | "
                           f"{verdict.upper()} | {result} | {answer.strip()[:120].replace('|', '/')} |")

        label = stability(results)
        summary.append((case, label, results))
        print(f"{case['id']:<16} {label:<12} {', '.join(results)}")

    # Counts
    stable_pass = sum(1 for _, label, _ in summary if label == "STABLE PASS")
    flaky = sum(1 for _, label, _ in summary if label == "FLAKY")
    stable_fail = sum(1 for _, label, _ in summary if label == "STABLE FAIL")
    all_results = [r for _, _, results in summary for r in results]

    print("\n" + "-" * 70)
    print(f"Stable pass: {stable_pass}   Flaky: {flaky}   Stable fail: {stable_fail}")
    print(f"Contradictions: {all_results.count('CONTRADICTION')}   "
          f"Fake quotes: {all_results.count('FAKE QUOTE')}   "
          f"Unclear: {all_results.count('UNCLEAR')}")
    print(f"Yes bias: said YES to {yes_to_no} of {no_answers_total} answers where the correct answer is NO")
    print("-" * 70)

    # Save the report
    REPORTS_FOLDER.mkdir(exist_ok=True)
    report_file = REPORTS_FOLDER / f"report-{started.strftime('%Y%m%d-%H%M')}.md"
    lines = [
        "# Pramaan Report",
        "",
        f"- **Date:** {started.strftime('%d %B %Y, %I:%M %p')}",
        f"- **Questions:** {len(cases)}, **runs per question:** {runs}",
        "",
        "## Summary",
        "",
        "| Stable Pass | Flaky | Stable Fail | Contradictions | Fake Quotes | Unclear | Yes Bias |",
        "|-------------|-------|-------------|----------------|-------------|---------|----------|",
        f"| {stable_pass} | {flaky} | {stable_fail} | {all_results.count('CONTRADICTION')} | "
        f"{all_results.count('FAKE QUOTE')} | {all_results.count('UNCLEAR')} | "
        f"{yes_to_no} of {no_answers_total} |",
        "",
        "## Stability by Question",
        "",
        "| Test | Rule | Correct | Stability | Results per Run |",
        "|------|------|---------|-----------|-----------------|",
    ]
    for case, label, results in summary:
        lines.append(f"| {case['id']} | {case['rule']} | {case['correct'].upper()} | {label} | {', '.join(results)} |")
    lines += [
        "",
        "## All Answers",
        "",
        "| Test | Run | Correct | Chatbot Said | Result | Answer |",
        "|------|-----|---------|--------------|--------|--------|",
        *details,
        "",
    ]
    report_file.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report saved: {report_file}")


if __name__ == "__main__":
    main()