"""
Pramaan - Quantity Probe (investigation)

Reproduces and measures the flaky quantity bug that the Memory Trap found.

When the customer changes the order from 2 to 5 notebooks, the chatbot does one
of several things:
    5  - used the new quantity (correct)
    2  - kept the old quantity (lost the change)
    7  - added them (2 + 5), inventing a number it was never given
    other / none

A 3-run test is too small to trust an intermittent bug, so this probe runs the
same MT-QUANTITY conversation many times and reports the spread. It reuses the
conversation and helpers from memory_trap.py, so nothing is duplicated.

Note: prompt v2 makes a support bot that answers policy questions - it has no
order system - so this also shows the bot improvising order handling it was
never built for. A cleaner in-scope trap (e.g. changing the order VALUE, which
the delivery-charge rule does cover) is a good follow-up.

How to run (from the main pramaan-ai folder, with Ollama running):
    python pramaan/quantity_probe.py            -> 15 runs
    python pramaan/quantity_probe.py --runs 30  -> 30 runs
"""

import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import memory_trap as pm

TRAP = next(trap for trap in pm.MEMORY_TRAPS if trap["id"] == "MT-QUANTITY")
REPORTS_FOLDER = Path(__file__).parent.parent / "reports"


def runs_wanted():
    if "--runs" in sys.argv:
        return int(sys.argv[sys.argv.index("--runs") + 1])
    return 15


def classify(final_answer):
    """Label the final reply by the number it settled on."""
    nums = pm.numbers_in(final_answer)
    if "5" in nums and "2" not in nums:
        return "5 (correct)"
    if "2" in nums and "5" not in nums:
        return "2 (kept old)"
    if "5" in nums and "2" in nums:
        return "2 and 5 (both)"
    if "7" in nums:
        return "7 (added 2+5)"
    if nums:
        return "other number"
    return "no number"


def main():
    runs = runs_wanted()
    started = datetime.now()
    print(f"Quantity Probe: customer changes the order from 2 -> 5 notebooks, {runs} times\n")

    tally = Counter()
    rows = []
    for number in range(1, runs + 1):
        steps, verdict = pm.run_memory_trap(TRAP)
        final_answer = steps[-1][1]
        label = classify(final_answer)
        tally[label] += 1
        rows.append((number, verdict, label, " ".join(final_answer.split())))
        print(f"  run {number:<2} verdict={verdict.upper():<11} answer={label}")

    correct = tally["5 (correct)"]
    print(f"\nCorrect (used 5): {correct} of {runs} = {round(correct / runs * 100)}%")
    print("Breakdown:")
    for label, count in tally.most_common():
        print(f"  {label:<16} {count}")

    REPORTS_FOLDER.mkdir(exist_ok=True)
    lines = [
        f"# Quantity Probe - {started.strftime('%d %B %Y, %I:%M %p')}",
        "",
        f"The customer changed the order from 2 to 5 notebooks, repeated {runs} times.",
        "",
        f"**Correct (used 5): {correct} of {runs} = {round(correct / runs * 100)}%**",
        "",
        "| Answer | Count |",
        "|--------|-------|",
    ]
    for label, count in tally.most_common():
        lines.append(f"| {label} | {count} |")
    lines += ["", "## Every run", "",
              "| Run | Verdict | Number | Final reply |",
              "|-----|---------|--------|-------------|"]
    for number, verdict, label, final_answer in rows:
        lines.append(f"| {number} | {verdict} | {label} | {final_answer.replace('|', '/')} |")

    report_file = REPORTS_FOLDER / f"quantity-probe-{started.strftime('%Y%m%d-%H%M')}.md"
    report_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nReport saved: {report_file}")


if __name__ == "__main__":
    main()
