# Experiment 09: Testing Through the Website, and Testing the Tester

## Objective

To test the ShopEasy chatbot the way a real customer uses it, through a website chat box with Playwright, and to make sure Pramaan's own verdicts can be trusted.

## Setup

- **App under test:** [ShopEasy demo shop](../demo_shop/) at http://localhost:8000, with a chat assistant (llama3.2 via Ollama, prompt v2)
- **Tool:** Pramaan [UI Runner](../pramaan/ui_runner.py), using Playwright to type each question into the chat box and read the reply
- **Questions:** the 10 Rule Twin boundary questions (498, 499, 500 rupees; day 6, 7, 8; Monday 8 AM, 9 AM, 5 PM; Sunday 11 AM)
- **Difference from Experiment 08:** questions were asked naturally, without "Start your answer with Yes or No"
- **Date:** 9 December 2026, 6 complete runs

## Finding 1: The "Yes or No" instruction caused most of the Yes bias

| | Experiment 08 (API, forced Yes/No) | Experiment 09 (website, natural question) |
|---|---|---|
| Said YES when the answer was NO | 3 or 4 of 5 per run | 0 or 1 of 5 per run |

Asked naturally, the chatbot was far more accurate. The test format itself had created much of the bug. A tester must check whether a failure comes from the app or from the test.

## Finding 2: Real boundary bugs, repeated across runs

| Boundary | Correct Answer | Wrong In | Example of a Wrong Answer |
|----------|----------------|----------|---------------------------|
| 500 rupees | Free delivery | 3 of 6 runs | "Since your order is exactly 500 rupees, the delivery charge will be 40 rupees." |
| Customer care, Monday 5 PM | Available | 4 of 6 runs | "Customer care is available from 9 AM to 5 PM, but it is closed at 5 PM." |
| Customer care, Monday 8 AM | Not available | 1 of 6 runs | "Since Monday has not started yet, it's still within the available hours. So, yes, customer care is available on Monday at 8 AM." |

In one 5 PM answer, the chatbot changed the policy's working hours from "9 AM to 6 PM" to "9 AM to 5 PM".

## Finding 3: The chatbot assumes the day

Several answers said "Since today is a Monday...", although the customer never said what day it was. Prompt v2 tells the chatbot never to assume the day, date, or time, so this rule is being broken.

## Finding 4: Pramaan's own reader made mistakes

Pramaan first read the chatbot's verdict with keywords only. Reviewing the reports and screenshots by hand showed problems:

| Version | Problem Found by Human Review |
|---------|-------------------------------|
| First word only | Correct natural answers ("delivery is free", "no longer eligible") were marked UNCLEAR |
| Last sentence | A correct "you are outside the allowed return period" was read as YES, because the last sentence was about customer care hours |
| Conclusion sentence | **False pass:** "it does not qualify for free delivery" was read as YES because it contains "free delivery", so a real bug was marked PASS |
| Negative words | Correct answers like "customer care is not available on Sundays", followed by the opening hours, were still misread |

Each fix solved one case, and the chatbot found a new way to phrase the next one. Keyword matching alone cannot keep up with natural language.

## The Fix: Two Readers and Canary Answers

| Rule | Verdict |
|------|---------|
| The answer starts with "Yes" or "No" | That word (what the customer reads first) |
| The keyword reader and the AI reader (llama3.1:8b) agree | Their answer |
| The keyword reader is unsure | The AI reader's answer |
| The readers give different answers | UNCLEAR, sent to human review |

Before every run, both readers are tested on **canary answers**: real chatbot answers whose correct verdicts are known.

| Canary Check | Correct | Sent to Human Review | Wrong | Reader Trust Score |
|--------------|---------|----------------------|-------|--------------------|
| 18 canaries | 15 | 3 | 0 | 100% |
| 22 canaries | 19 | 3 | 0 | 100% |

In every disagreement seen so far, the AI reader was right and the keyword reader was wrong.

## Final Run (6:04 PM)

- **Result:** 8 PASS, 1 CONTRADICTION, 1 UNCLEAR
- **Human review:** 9 of 10 verdicts were exactly right. The 1 UNCLEAR (Monday 8 AM) was a correct answer where the readers disagreed, so it was safely sent to a human.
- The CONTRADICTION was a real bug: the chatbot said customer care closes at 5 PM.

## Key Lessons

1. **Test like a real customer.** The format of a question can create or hide bugs.
2. **Boundaries are this chatbot's weak spot,** even when it quotes the correct rule.
3. **The testing tool needs testing too.** A green result from a tool that has not been checked can hide a real bug.
4. **When unsure, send it to a human.** An UNCLEAR result is safe. A wrong PASS is dangerous.

## What This Means for Pramaan

- Playwright UI testing works, with screenshot evidence for every failure.
- Canary answers turn "how much can we trust this result?" into a number: the Reader Trust Score.
- New real answers should keep being added to the canaries, so the evidence for each reader keeps growing.
