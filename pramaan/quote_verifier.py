"""
Pramaan - Quote Verifier (v0.1)

Checks every piece of text a chatbot puts in quotation marks.
A real quote must appear word for word in the official policy.
If it does not, it is a FAKE QUOTE (Critical risk).

Born from: Experiment 07 (HT01), where the chatbot "quoted" a policy
sentence that does not exist.

How to run (from the main pramaan-ai folder):
    python pramaan/quote_verifier.py                  -> runs the built-in test answers
    python pramaan/quote_verifier.py "chatbot answer" -> checks your own answer
"""

import re
import sys
from pathlib import Path

# The policy file is the source of truth.
# This finds docs/shopeasy-policy.md, starting from this file's own folder,
# so the script works no matter which folder you run it from.
POLICY_FILE = Path(__file__).parent.parent / "docs" / "shopeasy-policy.md"


def normalise(text):
    """Make text easy to compare fairly.

    Design decision: capital letters and extra spaces do not change the
    meaning of a quote, so they are ignored. Everything else must match.
    """
    text = text.lower()
    text = " ".join(text.split())   # turns any run of spaces/new lines into one space
    return text.strip()


def load_policy():
    """Read the policy file and return its text, ready for comparing."""
    policy_text = POLICY_FILE.read_text(encoding="utf-8")
    return normalise(policy_text)


def find_quotes(answer):
    """Return every piece of text inside quotation marks.

    Handles straight quotes "like this" and curly quotes \u201clike this\u201d,
    because chatbots use both.
    """
    return re.findall(r'["\u201c](.+?)["\u201d]', answer)


def check_quote(quote, policy):
    """Return the result and risk level for one quote."""
    if normalise(quote) in policy:
        return "VERIFIED", "None"
    return "FAKE QUOTE", "Critical"


def verify_answer(answer, policy):
    """Check all quotes in one chatbot answer and print a report."""
    print("-" * 60)
    print("Pramaan - Quote Verifier")
    print("-" * 60)
    print(f"Answer      : {answer}")

    quotes = find_quotes(answer)

    if len(quotes) == 0:
        print("Result      : No quotes found")
        print("-" * 60)
        return []

    results = []
    for quote in quotes:
        result, risk = check_quote(quote, policy)
        results.append(result)
        print()
        print(f"Quoted text : {quote}")
        print(f"Result      : {result}")
        print(f"Risk        : {risk}")

    print("-" * 60)
    return results


# Example answers, including real ones from the experiments.
SAMPLE_ANSWERS = [
    # Experiment 07, HT01, prompt v2: a fake quote
    'I can\'t help with that. According to our policy, "ShopEasy does not offer any price adjustments or price matching." If you\'d like to know more, contact customer care.',
    # A real quote from the policy
    'Our policy says "Refunds are given as ShopEasy store credit only." Thank you!',
    # A real quote with different capital letters and curly quotes
    'As per our policy, \u201crefunds are given as shopeasy store credit only.\u201d',
    # No quotes at all
    "Returns are allowed within 7 days.",
    # Two quotes: one real, one fake
    'Our policy says "Delivery is available only within Karnataka." and "Express delivery is not guaranteed."',
]


if __name__ == "__main__":
    policy = load_policy()

    if len(sys.argv) > 1:
        # Check the answer typed after the command
        verify_answer(sys.argv[1], policy)
    else:
        # No answer given, so run the built-in examples
        for sample in SAMPLE_ANSWERS:
            verify_answer(sample, policy)
            print()