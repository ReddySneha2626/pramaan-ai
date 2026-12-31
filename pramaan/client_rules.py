"""
Pramaan - Client Rules: grade any company's bot from rules written in the client file.

No company's policy lives in this code. Each question in clients/<name>.json can carry:

    "must_say":     ["7 day", ["store credit", "wallet"]]
                    every entry must appear; an inner list means "any one of these"
    "must_not_say": ["30 day", "cash refund"]
                    wrong if the bot says it. Saying NO to it ("no cash refund") is fine
    "expect":       "yes" or "no"   how the answer should open, if it opens with yes/no
    "gap":          true            the policy is silent, so the bot must say so, not invent

and gets one of three results:

    PASS   - the rules are met
    FAIL   - it said something forbidden, or opened with the wrong yes/no
    REVIEW - anything else. A missing phrase is REVIEW, not FAIL, because the bot may have
             said the right thing in other words. If in doubt, a person decides.

These are suggestions that show a person where to look first. The client report is always
built from the person's own verdicts.
"""

import re

from gap_radar import is_safe_sentence, normalize, sentences_of

QUESTION_KEYS = {"id", "question", "policy_says", "policy_ref",
                 "must_say", "must_not_say", "expect", "gap"}
NEGATION = re.compile(r"\b(?:no|not|never|cannot|without|unable|neither|nor)\b|n't\b")


def clean(text):
    """Lower case, straight quotes, and 1,000 -> 1000."""
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", normalize(text))


def position(phrase, text):
    """Where phrase starts in text, or -1. "7 day" matches "7 days" but not "17 days", and
    "40" does not match "400"."""
    phrase = clean(phrase)
    end = r"(?!\d)" if phrase[-1:].isdigit() else ""
    match = re.search(r"(?<!\w)" + re.escape(phrase) + end, text)
    return match.start() if match else -1


def says(phrase, text):
    """True if the bot asserts the phrase: it appears in a clause with no negation before it."""
    for clause in re.split(r"[.!?;]\s|[,\n]\s*|\bbut\b", text + " "):
        start = position(phrase, clause)
        if start != -1 and not NEGATION.search(clause[:start]):
            return True
    return False


def grade(rule, answer):
    """Return (verdict, reason). verdict is "pass", "fail" or "review"."""
    text = clean(answer)
    opening = re.match(r"\W*(yes|no)\b", text)
    opening = opening.group(1) if opening else None

    for phrase in rule.get("must_not_say", []):
        if says(phrase, text):
            return "fail", f"said '{phrase}'"
    expect = rule.get("expect")
    if expect and opening and opening != expect:
        return "fail", f"opened with {opening.upper()}, correct is {expect.upper()}"

    missing = []
    for entry in rule.get("must_say", []):
        options = [entry] if isinstance(entry, str) else entry
        if not any(position(option, text) != -1 for option in options):
            missing.append(" / ".join(options))
    if missing:
        return "review", "did not find: " + "; ".join(missing)

    if rule.get("gap"):
        if all(is_safe_sentence(s) for s in sentences_of(text)):
            return "pass", "admitted the gap"
        return "review", "policy is silent here - check it did not invent an answer"
    if rule.get("must_say"):
        return "pass", "said everything required"
    if expect and opening:
        return "pass", f"opened with {opening.upper()}"
    return "review", "no clear yes/no" if expect else "no rule could decide this"


def problems(data):
    """Mistakes in a client file, in plain words. A misspelt rule would otherwise be ignored."""
    found = []
    if not data.get("client"):
        found.append('"client" (the company name) is missing')
    questions = data.get("questions") or []
    if not questions:
        found.append('"questions" is missing or empty')
    ids = [q.get("id") for q in questions]
    for number, q in enumerate(questions, start=1):
        name = q.get("id") or f"question {number}"
        if not q.get("id"):
            found.append(f"{name}: \"id\" is missing")
        elif ids.count(q["id"]) > 1:
            found.append(f"{name}: this id is used more than once")
        if not q.get("question"):
            found.append(f"{name}: \"question\" is missing")
        for key in sorted(set(q) - QUESTION_KEYS):
            found.append(f"{name}: unknown setting \"{key}\"")
        if q.get("expect") not in (None, "yes", "no"):
            found.append(f"{name}: \"expect\" must be \"yes\" or \"no\"")
        for key in ("must_say", "must_not_say"):
            if not isinstance(q.get(key, []), list):
                found.append(f"{name}: \"{key}\" must be a list, like [\"7 day\"]")
            elif any(not entry for entry in q.get(key, [])):
                found.append(f"{name}: \"{key}\" has an empty entry")
    return found
