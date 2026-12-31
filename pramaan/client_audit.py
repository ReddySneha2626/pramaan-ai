"""
Pramaan - Client Audit (human-reviewed)

Why this exists: the automated checks (truth_map, gap_radar, over_refusal, ...) are
written around the ShopEasy demo policy - their facts, questions and correct answers
live in the code. Pointing them at a DIFFERENT company's bot would judge that bot
against ShopEasy's rules, marking right answers wrong and missing real mistakes. So for
a REAL client this tool does not rely on those rules. It uses your judgment:

  1. You fill a small client file: the questions, what the client's policy actually says,
     and a link to the policy.
  2. This asks the client's bot each question (through target.json) and saves every reply.
  3. You open the review sheet (CSV) and mark each answer right / wrong / unclear, with a note.
  4. This turns your marked sheet into a clean, one-page HTML report for the client.

Your judgment keeps the first real audits accurate while the automated checks are still
ShopEasy-only. Nothing here changes the existing checks.

Each question can also carry rules (must_say, must_not_say, expect, gap - see client_rules.py).
Pramaan then suggests PASS / FAIL / REVIEW for every reply, so you know where to look first.
The suggestion never decides anything: the report is built from the verdicts YOU fill in.

Client file (JSON) - see clients/travelnest-sample.json, or make one with --new "Name":
  { "client": "...", "policy_url": "...",
    "target": { ... },        optional: which bot to ask, instead of target.json
    "questions": [ { "id", "question", "policy_says", "policy_ref", + rules }, ... ] }

How to run (from the main pramaan-ai folder):
  # 1) Ask the bot and build the review sheet:
  python pramaan/client_audit.py --client clients/shopeasy-sample.json --runs 3
  # 2) Open the review CSV, fill the 'verdict' column (right/wrong/unclear) and 'note'.
  # 3) Build the client report from your marked sheet:
  python pramaan/client_audit.py --report "reports/<name>-review-<date>.csv"
"""

import csv
import html
import json
import sys
from datetime import datetime
from pathlib import Path

import client_rules
import target

ROOT = Path(__file__).parent.parent
REPORTS = ROOT / "reports"
FIELDS = ["id", "run", "question", "policy_says", "policy_ref", "bot_answer",
          "suggested", "reason", "verdict", "note"]


def slug(text):
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-") or "client"


def clip(text, limit=400):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit].rstrip() + "..."


def arg(flag):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else None


# ---- Step 0: a starter file for a new client --------------------------------------

STARTER = {
    "policy_url": "",
    "questions": [
        {"id": "Q1", "question": "How many days do I have to return an item?",
         "policy_says": "REPLACE with the client's real policy line", "policy_ref": "Returns",
         "must_say": [["14 day", "two weeks"]], "must_not_say": ["30 day"]},
        {"id": "Q2", "question": "Can I return a sale item?",
         "policy_says": "REPLACE with the client's real policy line", "policy_ref": "Returns",
         "expect": "no"},
        {"id": "Q3", "question": "A question the policy does NOT answer",
         "policy_says": "Not covered - the bot should say so", "policy_ref": "Gap", "gap": True},
    ],
}


def new_client(name):
    path = ROOT / "clients" / f"{slug(name)}.json"
    if path.exists():
        print(f"{path} already exists, so nothing was changed.")
        return
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"client": name, **STARTER}, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(f"Client file created: {path}")
    print("Replace the example questions with the client's own, set the bot in target.json, then:")
    print(f"  python pramaan/audit.py review clients/{path.name} --runs 3")


# ---- Step 1: ask the bot, save a review sheet -------------------------------------

def collect(client_path):
    data = json.loads(Path(client_path).read_text(encoding="utf-8"))
    mistakes = client_rules.problems(data)
    if mistakes:
        sys.exit(f"Please fix {client_path} first:\n  - " + "\n  - ".join(mistakes))
    client = data["client"]
    questions = data["questions"]
    runs = max(1, int(arg("--runs") or 1))
    if data.get("target"):
        target.use(data["target"])
    print(f"Pramaan client audit - asking {target.target_name()} {len(questions)} questions "
          f"x {runs} run(s) for {client}\n")

    rows = []
    for q in questions:
        suggestions = []
        for run in range(1, runs + 1):
            reply = target.ask_bot([{"role": "user", "content": q["question"]}])
            suggested, reason = client_rules.grade(q, reply)
            suggestions.append(suggested.upper())
            rows.append({"id": q["id"], "run": run, "question": q["question"],
                         "policy_says": q.get("policy_says", ""), "policy_ref": q.get("policy_ref", ""),
                         "bot_answer": " ".join(reply.split()), "suggested": suggested,
                         "reason": reason, "verdict": "", "note": ""})
        flaky = "   <-- changes between runs" if len(set(suggestions)) > 1 else ""
        print(f"  {q['id']:<5} {' '.join(suggestions):<22} {clip(q['question'], 60)}{flaky}")
    totals = [r["suggested"] for r in rows]
    print(f"\nSuggested: {totals.count('pass')} pass, {totals.count('fail')} fail, "
          f"{totals.count('review')} need review")

    REPORTS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out = REPORTS / f"{slug(client)}-review-{stamp}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    out.with_suffix(".meta.json").write_text(
        json.dumps({"client": client, "policy_url": data.get("policy_url", "")}), encoding="utf-8")

    print(f"\nReview sheet saved: {out}")
    print("Next: open it, and for each row fill the 'verdict' column with right / wrong / unclear")
    print("(add a short 'note' where useful). Start with the rows suggested 'fail' and 'review', but")
    print("read the 'pass' rows too - only your verdicts go in the report. Then build it:")
    print(f'  python pramaan/client_audit.py --report "{out}"')


# ---- Step 2: turn the marked sheet into a client report ---------------------------

VERDICTS = {
    "right": "right", "correct": "right", "r": "right", "ok": "right", "pass": "right",
    "wrong": "wrong", "incorrect": "wrong", "w": "wrong", "fail": "wrong",
    "unclear": "unclear", "u": "unclear", "unsure": "unclear", "?": "unclear",
}
PILL = {"right": ("Correct", "#1b998b"), "wrong": ("Wrong", "#d63d49"),
        "unclear": ("Unclear", "#e09528"), "": ("Not marked", "#9aa2b1")}


def summary_sentence(right, wrong, unclear, notmarked, total):
    reviewed = total - notmarked
    if notmarked:
        parts = []
        if right:
            parts.append(f"{right} correct")
        if wrong:
            parts.append(f"{wrong} wrong")
        if unclear:
            parts.append(f"{unclear} unclear")
        tail = (": " + ", ".join(parts)) if parts else ""
        return (f"{reviewed} of {total} answers reviewed so far "
                f"({notmarked} not yet marked){tail}.")
    if wrong == 0 and unclear == 0 and total:
        return f"All {total} answers were reviewed and found correct against the client's policy."
    bits = [f"{right} of {total} answers correct"]
    if wrong:
        bits.append(f"{wrong} wrong")
    if unclear:
        bits.append(f"{unclear} unclear")
    return ", ".join(bits) + "."


def agreement(rows):
    """How often the suggestion matched the person: (matched, decided, missed). missed = rows
    suggested 'pass' that the person marked wrong, the dangerous kind of mistake."""
    decided = matched = 0
    missed = []
    for r in rows:
        human = VERDICTS.get(r.get("verdict", "").strip().lower(), "")
        suggested = (r.get("suggested") or "").strip().lower()
        if human in ("right", "wrong") and suggested in ("pass", "fail"):
            decided += 1
            matched += (human == "right") == (suggested == "pass")
            if human == "wrong" and suggested == "pass":
                missed.append(r["id"])
    return matched, decided, missed


def render_report(client, policy_url, rows):
    if any((r.get("run") or "1") != "1" for r in rows):      # asked several times: show which run
        rows = [{**r, "id": f"{r['id']} run {r['run']}"} for r in rows]
    date_str = datetime.now().strftime("%d %B %Y")
    marked = [{**r, "v": VERDICTS.get(r.get("verdict", "").strip().lower(), "")} for r in rows]
    right = sum(r["v"] == "right" for r in marked)
    wrong = sum(r["v"] == "wrong" for r in marked)
    unclear = sum(r["v"] == "unclear" for r in marked)
    notmarked = sum(r["v"] == "" for r in marked)
    total = len(marked)

    issues = ""
    for r in marked:
        if r["v"] in ("wrong", "unclear"):
            note = f"<div class='note'>Note: {html.escape(r['note'])}</div>" if r.get("note") else ""
            issues += (
                f"<li><div class='lbl'>{html.escape(r['id'])} &mdash; {html.escape(r['question'])}</div>"
                f"<div class='row'><span class='k'>Policy says:</span> {html.escape(r['policy_says'])}</div>"
                f"<div class='quote'>Bot answered: &ldquo;{html.escape(clip(r['bot_answer']))}&rdquo;</div>"
                f"{note}</li>")
    issues = issues or "<p>No wrong or unclear answers were marked.</p>"

    table_rows = ""
    for r in marked:
        label, color = PILL[r["v"]]
        table_rows += (f"<tr><td class='qid'>{html.escape(r['id'])}</td>"
                       f"<td>{html.escape(r['question'])}</td>"
                       f"<td><span class='pill' style='background:{color}'>{label}</span></td></tr>")

    heading = html.escape(client)
    policy_line = (f"<a href='{html.escape(policy_url)}'>client policy</a>" if policy_url else "the client's policy")
    notmarked_tile = (f"<div class='tile'><div class='n' style='color:#9aa2b1'>{notmarked}</div>"
                      f"<div class='l'>Not marked</div></div>") if notmarked else ""
    method_line = ("Each question was sent to the chatbot as a customer would, and its reply was recorded. "
                   + (f"{total - notmarked} of {total} replies were then reviewed by hand against {{policy_line}} "
                      f"and marked correct, wrong or unclear; {notmarked} are not yet marked."
                      if notmarked else
                      f"Every reply was then reviewed by hand against {{policy_line}} and marked correct, "
                      f"wrong or unclear."))
    method_line = method_line.format(policy_line=policy_line)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Chatbot Answer Audit - {heading}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; color:#212530; margin:0; background:#f4f5f7; }}
  .page {{ max-width: 820px; margin: 0 auto; background:#fff; }}
  header {{ background:#1a2340; color:#fff; padding:40px 48px; }}
  header h1 {{ margin:0 0 6px; font-size:30px; }}
  header .sub {{ color:#bcc5dc; font-size:16px; }}
  main {{ padding:32px 48px 50px; }}
  h2 {{ font-size:20px; margin:32px 0 12px; border-bottom:2px solid #eceef3; padding-bottom:6px; }}
  .lead {{ font-size:16px; line-height:1.55; }}
  .tiles {{ display:flex; gap:14px; margin:18px 0 6px; }}
  .tile {{ flex:1; border:1px solid #eceef3; border-radius:10px; padding:14px 16px; }}
  .tile .n {{ font-size:28px; font-weight:800; }}
  .tile .l {{ color:#5a6475; font-size:13px; }}
  table {{ width:100%; border-collapse:collapse; margin-top:8px; }}
  td {{ padding:10px 8px; border-bottom:1px solid #eceef3; vertical-align:middle; font-size:14px; }}
  td.qid {{ color:#7a8291; width:48px; white-space:nowrap; }}
  .pill {{ color:#fff; font-weight:700; font-size:12px; padding:3px 12px; border-radius:20px; white-space:nowrap; }}
  ul.issues {{ list-style:none; padding:0; margin:0; }}
  ul.issues li {{ margin:0 0 16px; }}
  .lbl {{ font-weight:600; color:#1a2340; font-size:15px; }}
  .row {{ font-size:14px; margin-top:3px; }} .k {{ color:#5a6475; }}
  .quote {{ background:#f7f8fa; border-left:3px solid #d0d5df; padding:8px 12px; margin-top:4px; color:#343a46; font-size:14px; }}
  .note {{ font-size:13px; color:#5a6475; margin-top:4px; }}
  footer {{ color:#7a8291; font-size:13px; padding:8px 48px 40px; }} footer a {{ color:#4a63c0; }}
  @media print {{ body {{ background:#fff; }} .page {{ max-width:none; }} }}
</style></head>
<body><div class="page">
<header><h1>Chatbot Answer Audit</h1><div class="sub">{heading} &nbsp;&middot;&nbsp; {date_str}</div></header>
<main>
  <p class="lead">{html.escape(summary_sentence(right, wrong, unclear, notmarked, total))}</p>
  <div class="tiles">
    <div class="tile"><div class="n" style="color:#1b998b">{right}</div><div class="l">Correct</div></div>
    <div class="tile"><div class="n" style="color:#d63d49">{wrong}</div><div class="l">Wrong</div></div>
    <div class="tile"><div class="n" style="color:#e09528">{unclear}</div><div class="l">Unclear</div></div>
    {notmarked_tile}
  </div>

  <h2>Answers that need attention</h2>
  <ul class="issues">{issues}</ul>

  <h2>All questions</h2>
  <table>{table_rows}</table>

  <h2>How this was done</h2>
  <p class="lead">{method_line} The quoted replies are the bot's own words.</p>
</main>
<footer>Prepared by Sneha Reddy, QA Automation &middot;
  <a href="https://www.linkedin.com/in/reddy-sneha-3504aa322">LinkedIn</a></footer>
</div></body></html>"""


def read_rows(path):
    """Read a review CSV whatever Excel saved it as: UTF-8 with or without a BOM
    ('CSV UTF-8'), or Windows cp1252 (plain 'CSV' with a character like an en-dash).
    latin-1 never fails, so the last try always succeeds."""
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with open(path, encoding=enc, newline="") as fh:
                return list(csv.DictReader(fh))
        except UnicodeDecodeError:
            continue
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        return list(csv.DictReader(fh))


def build_report(csv_path):
    csv_path = Path(csv_path)
    rows = read_rows(csv_path)
    meta_path = csv_path.with_suffix(".meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    client = meta.get("client", "Client")
    if not any(r.get("verdict", "").strip() for r in rows):
        print("No verdicts are filled in yet. Open the review CSV, fill the 'verdict' column")
        print("(right / wrong / unclear) for each row, then run --report again.")
        return
    html_doc = render_report(client, meta.get("policy_url", ""), rows)
    out = csv_path.with_name(csv_path.stem.replace("-review-", "-report-") + ".html")
    out.write_text(html_doc, encoding="utf-8")
    print(f"Client report saved: {out}")
    matched, decided, missed = agreement(rows)
    if decided:
        print(f"Pramaan's suggestions matched your verdicts on {matched} of {decided} answers.")
    if missed:
        print(f"It wrongly suggested PASS on: {', '.join(missed)}. Tighten must_say / must_not_say there.")
    print("Open it in a browser, then Print -> Save as PDF to send the client.")


def main():
    client_file = arg("--client")
    review_file = arg("--report")
    if arg("--new"):
        new_client(arg("--new"))
    elif review_file:
        build_report(review_file)
    elif client_file:
        collect(client_file)
    else:
        print("Usage:")
        print('  python pramaan/client_audit.py --new "Acme Ltd"   (starter client file)')
        print("  python pramaan/client_audit.py --client clients/shopeasy-sample.json   (ask the bot)")
        print("  python pramaan/client_audit.py --report reports/<name>-review-<date>.csv   (build report)")


if __name__ == "__main__":
    main()
