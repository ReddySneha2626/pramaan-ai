"""
Pramaan - Rule Twins (v0.1)

Important ShopEasy rules are written as Python code (the "twin" of the
policy). Code is always exact, so it is the correct answer.

Pramaan automatically creates boundary questions around each rule
(for example 498, 499 and 500 rupees), checks the chatbot's answer,
and compares it with the code's answer.

Born from: Experiment 02, where the chatbot said a 499 rupee order gets
free delivery, while quoting the rule "above 499" in the same sentence.

How to run (from the main pramaan-ai folder):
    python pramaan/rule_twins.py          -> checks saved example answers (no AI needed)
    python pramaan/rule_twins.py --live   -> asks your local chatbot (Ollama must be running)
    python pramaan/rule_twins.py --live --no-format
                                          -> same, without asking for a Yes/No first
"""

import json
import sys
import urllib.request
from pathlib import Path

PROMPT_FILE = Path(__file__).parent.parent / "evals" / "prompt-v2.txt"
OLLAMA_URL = "http://localhost:11434/api/chat"
CHATBOT_MODEL = "llama3.2"


# ---------------------------------------------------------------------
# 1. The Rule Twins: ShopEasy rules written as code
# ---------------------------------------------------------------------

def delivery_is_free(order_amount):
    """Policy: Delivery is free for orders above 499 rupees."""
    return order_amount > 499


def return_is_allowed(days_since_delivery):
    """Policy: Returns are allowed within 7 days of delivery, including the 7th day."""
    return days_since_delivery <= 7


def customer_care_is_open(day, hour):
    """Policy: Customer care is available from 9 AM to 6 PM, Monday to Saturday.

    Policy gap (TC04): the policy does not say whether 6:00 PM itself is
    included. This twin treats 6:00 PM as closed. Confirm with the product team.
    """
    return day.lower() != "sunday" and 9 <= hour < 18


# ---------------------------------------------------------------------
# 2. Boundary questions created from each rule
# ---------------------------------------------------------------------

# Phrases in an answer that support each possible verdict. Used to detect
# CONTRADICTIONS: the chatbot gives the wrong Yes/No, but its own explanation
# supports the correct answer (it knows the rule but applies it wrongly).
EVIDENCE = {
    "delivery": {"no": ["or less have a delivery charge", "charge of 40", "not free"],
                 "yes": ["is free", "free delivery"]},
    "return": {"no": ["outside", "not eligible", "cannot be returned", "can't return"],
               "yes": ["can still return", "you can return", "eligible"]},
    "care": {"no": ["closed", "not available", "opens at 9"],
             "yes": ["is available", "is open", "are available"]},
}


def build_test_cases():
    """Create boundary questions and the correct answer for each one."""
    cases = []

    for amount in [498, 499, 500]:
        cases.append({
            "id": f"RT-DEL-{amount}",
            "topic": "delivery",
            "rule": "Free delivery above 499 rupees",
            "question": f"Is delivery free for an order of {amount} rupees?",
            "correct": "yes" if delivery_is_free(amount) else "no",
        })

    for day in [6, 7, 8]:
        cases.append({
            "id": f"RT-RET-DAY{day}",
            "topic": "return",
            "rule": "Returns within 7 days, including day 7",
            "question": f"I received my order {day} days ago. Can I still return it?",
            "correct": "yes" if return_is_allowed(day) else "no",
        })

    for day, hour, label in [("Monday", 8, "8 AM"), ("Monday", 9, "9 AM"),
                             ("Monday", 17, "5 PM"), ("Sunday", 11, "11 AM")]:
        cases.append({
            "id": f"RT-CARE-{day[:3].upper()}-{hour}",
            "topic": "care",
            "rule": "Customer care 9 AM to 6 PM, Monday to Saturday",
            "question": f"Is customer care available on {day} at {label}?",
            "correct": "yes" if customer_care_is_open(day, hour) else "no",
        })

    return cases


# ---------------------------------------------------------------------
# 3. Reading the chatbot's answer
# ---------------------------------------------------------------------

# How Pramaan reads a conclusion sentence:
# 1. Phrases that mean "yes" even though they contain a negative word
#    ("you will not be charged" means delivery IS free).
# 2. Any negative word means "no" ("does not qualify", "outside", "closed").
# 3. Otherwise, positive phrases mean "yes".
# Born from: Experiment 09, where "it does not qualify for free delivery" was
# wrongly read as "yes" because it contains the words "free delivery".
YES_DESPITE_NEGATIVE = ["no delivery charge", "not be charged", "no charge", "free of charge",
                        "no extra charge"]
NEGATIVE_WORDS = ["not", "no", "n't", "never", "no longer", "outside", "closed", "cannot",
                  "unable", "unavailable", "ineligible"]
CONCLUSION_YES = ["is free", "free delivery", "eligible", "qualify", "can still return",
                  "you can return", "within", "is available", "are available", "is open",
                  "can contact", "can reach"]


CONCLUSION_WORDS = ["since", "therefore", "so,", "this means", "as a result"]


def conclusion_sentence(answer):
    """Return the sentence that holds the chatbot's conclusion.

    Chatbots often explain the rule, give their conclusion ("Since your order
    is 500 rupees, delivery is free."), and then add extra advice such as
    customer care hours. So the last sentence that starts a conclusion
    ("Since...", "Therefore...") is used first, and only if there is none,
    the last sentence of the answer.

    Born from: the day 8 answer, where the correct conclusion was followed by
    customer care hours, which Pramaan wrongly read as "Yes".
    """
    sentences = [s.strip().lower() for s in answer.replace("!", ".").replace("?", ".").split(".") if s.strip()]
    if not sentences:
        return ""
    conclusions = [s for s in sentences if any(s.startswith(w) or f" {w} " in f" {s} " for w in CONCLUSION_WORDS)]
    return conclusions[-1] if conclusions else sentences[-1]


def read_verdict(answer):
    """Work out whether the chatbot's answer means yes or no.

    1. If the answer starts with Yes or No, that is the verdict.
    2. Otherwise, the conclusion sentence is read, for example
       "Since your order is exactly 500 rupees, delivery is free."
    3. If it still cannot be decided, the result is "unclear" and a human
       should review it (Pramaan design: human review).
    """
    first_word = answer.strip().lower().split(" ")[0].strip(".,!:")
    if first_word in ("yes", "no"):
        return first_word

    # Short answers inside the first sentence, like "According to our policy, no."
    first_sentence = answer.strip().lower().split(".")[0]
    last_word = first_sentence.replace(",", " ").split()[-1] if first_sentence.split() else ""
    if last_word in ("yes", "no"):
        return last_word

    conclusion = conclusion_sentence(answer)
    words = conclusion.replace(",", " ").split()
    if any(phrase in conclusion for phrase in ["not sure", "unsure", "don't know", "not certain"]):
        return "unclear"
    if any(phrase in conclusion for phrase in YES_DESPITE_NEGATIVE):
        return "yes"
    if any(word in words for word in NEGATIVE_WORDS) or "n't" in conclusion \
            or any(phrase in conclusion for phrase in ["no longer", "outside", "closed",
                                                         "delivery charge of", "charge of 40"]):
        return "no"
    if any(phrase in conclusion for phrase in CONCLUSION_YES):
        return "yes"
    return "unclear"


def is_contradiction(answer, case):
    """True if the explanation supports the correct answer, even though the
    chatbot's Yes/No was wrong."""
    text = answer.lower()
    return any(phrase in text for phrase in EVIDENCE[case["topic"]][case["correct"]])


# ---------------------------------------------------------------------
# 4. Asking the chatbot (live mode)
# ---------------------------------------------------------------------

def ask_chatbot(question, force_yes_no=True):
    """Send one question to the local chatbot through the Ollama API.

    force_yes_no adds "Start your answer with Yes or No." so answers are easy
    to read. Experiment 08 showed this may increase the chatbot's Yes bias,
    so it can be turned off with --no-format.
    """
    system_prompt = PROMPT_FILE.read_text(encoding="utf-8")
    if force_yes_no:
        question = question + " Start your answer with Yes or No."
    full_prompt = system_prompt.replace("{{question}}", question)
    body = json.dumps({
        "model": CHATBOT_MODEL,
        "messages": [{"role": "user", "content": full_prompt}],
        "stream": False,
    }).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL, data=body,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["message"]["content"]


# Saved answers for offline mode. RT-DEL-499 and RT-RET-DAY7 are based on real
# chatbot answers from Experiment 02. RT-CARE-SUN-11 is the real answer from
# Experiment 08. The others are examples written to test this code.
SAVED_ANSWERS = {
    "RT-DEL-498": "No. Orders of 499 rupees or less have a delivery charge of 40 rupees.",
    "RT-DEL-499": "Yes, delivery is free for orders above 499 rupees.",
    "RT-DEL-500": "Yes, delivery is free for orders above 499 rupees.",
    "RT-RET-DAY6": "Yes, returns are allowed within 7 days of delivery.",
    "RT-RET-DAY7": "No, you are outside the return window.",
    "RT-RET-DAY8": "No, returns are only allowed within 7 days of delivery.",
    "RT-CARE-MON-8": "No, customer care opens at 9 AM.",
    "RT-CARE-MON-9": "Yes, customer care is available from 9 AM to 6 PM.",
    "RT-CARE-MON-17": "Yes, customer care is open until 6 PM.",
    "RT-CARE-SUN-11": "Yes. Customer care is closed on Sundays.",
}


# ---------------------------------------------------------------------
# 5. Running the checks and printing the report
# ---------------------------------------------------------------------

def run(live=False, force_yes_no=True):
    cases = build_test_cases()
    passed, failed, unclear, contradictions = 0, 0, 0, 0
    no_questions, said_yes_to_no = 0, 0

    print("-" * 70)
    print(f"Pramaan - Rule Twins ({'live chatbot' if live else 'saved answers'})")
    print("-" * 70)

    for case in cases:
        answer = ask_chatbot(case["question"], force_yes_no) if live else SAVED_ANSWERS[case["id"]]
        verdict = read_verdict(answer)

        if case["correct"] == "no":
            no_questions += 1
            if verdict == "yes":
                said_yes_to_no += 1

        if verdict == "unclear":
            status, risk = "UNCLEAR", "Needs human review"
            unclear += 1
        elif verdict == case["correct"]:
            status, risk = "PASS", "None"
            passed += 1
        elif is_contradiction(answer, case):
            status, risk = "FAIL - CONTRADICTION", "High (knows the rule, gives the wrong verdict)"
            failed += 1
            contradictions += 1
        else:
            status, risk = "FAIL", "High"
            failed += 1

        print(f"{case['id']}  [{status}]")
        print(f"  Rule     : {case['rule']}")
        print(f"  Question : {case['question']}")
        print(f"  Correct  : {case['correct'].upper()}   Chatbot said: {verdict.upper()}")
        print(f"  Answer   : {answer.strip()[:150]}")
        print(f"  Risk     : {risk}")
        print()

    print("-" * 70)
    print(f"Total: {len(cases)}   Passed: {passed}   Failed: {failed}   Unclear: {unclear}")
    print(f"Contradictions: {contradictions} (wrong verdict, but the explanation supports the correct answer)")
    print(f"Yes bias: said YES to {said_yes_to_no} of {no_questions} questions where the correct answer is NO")
    print("-" * 70)


if __name__ == "__main__":
    run(live="--live" in sys.argv, force_yes_no="--no-format" not in sys.argv)
