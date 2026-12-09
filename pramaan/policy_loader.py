"""
Pramaan - Policy Loader (v0.1)

Reads the official policy file and splits it into small facts, each with
an ID (F01, F02, ...) and its section. These fact IDs are the foundation
of the Truth Map: later, every claim in a chatbot answer will be linked
to a fact ID, or flagged as an orphan claim.

It also saves the facts to docs/policy-facts.json, so other tools can use them.

How to run (from the main pramaan-ai folder):
    python pramaan/policy_loader.py
"""

import json
from pathlib import Path

POLICY_FILE = Path(__file__).parent.parent / "docs" / "shopeasy-policy.md"
FACTS_FILE = Path(__file__).parent.parent / "docs" / "policy-facts.json"


def load_facts():
    """Return a list of facts from the policy file.

    Each line starting with "- " under a "## Section" heading becomes one fact.
    """
    facts = []
    section = "General"

    for line in POLICY_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- "):
            facts.append({
                "id": f"F{len(facts) + 1:02d}",
                "section": section,
                "text": line[2:].strip(),
            })

    return facts


def main():
    facts = load_facts()

    print("-" * 70)
    print(f"Pramaan - Policy Loader: {len(facts)} facts found")
    print("-" * 70)
    for fact in facts:
        print(f"{fact['id']}  [{fact['section']}]  {fact['text']}")
    print("-" * 70)

    FACTS_FILE.write_text(json.dumps(facts, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved: {FACTS_FILE}")


if __name__ == "__main__":
    main()