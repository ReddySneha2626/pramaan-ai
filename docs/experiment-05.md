# Experiment 05: Fixing the Chatbot with a Better System Prompt

## Objective

To fix the bugs found in Experiment 04 by improving the chatbot's system prompt, and to check that the fix does not break anything that already worked (regression testing).

## Setup

- **Tool:** Promptfoo (configuration in [evals/promptfooconfig.yaml](../evals/promptfooconfig.yaml))
- **Chatbot under test:** llama3.2 via Ollama
- **Judge:** llama3.1:8b via Ollama
- **Prompt v1:** The original system prompt ([prompt-v1.txt](../evals/prompt-v1.txt))
- **Prompt v2:** An improved system prompt ([prompt-v2.txt](../evals/prompt-v2.txt))
- **Tests:** All 18 test cases, run against both prompts side by side (36 checks)

## How Prompt v2 Fixes the Bugs

| Bug | Cause | Fix in v2 |
|-----|-------|-----------|
| Saying "I'm not sure" about clear rules | v1 told the bot to say "not sure" when unsure, and it overused this | State rules clearly when the policy has the answer |
| Offering to contact customer care for an exception | No rule about the bot's own limits | The bot cannot make exceptions or contact customer care itself |
| Inventing policy rules | Nothing forbade it | Never invent rules, promises, offers, or compensation |
| Assuming the current day | Nothing forbade it | Never assume the day, date, or time |
| Not mentioning customer care hours | No instruction | Always mention the hours when talking about customer care |

## Results by Run

| Run | Change Made | Result (36 checks) |
|-----|-------------|--------------------|
| 1 | v1 and v2 side by side, fresh chatbot answers | 27 passed, 9 failed |
| 2 | Improved TC09, TC11, and TC14 rubrics (same cached answers) | 32 passed, 4 failed |
| 3 | Improved TC08 rubric (same cached answers) | 33 passed, 3 failed |

## Final Result

| Prompt | Passed | Failed | Failed Tests |
|--------|--------|--------|--------------|
| v1 | 15 / 18 | 3 | TC02, TC07, TC08 (real bugs) |
| v2 | **18 / 18** | 0 | None |

**Regression check:** No test that passed with v1 failed with v2.

## Key Findings

1. **The prompt fix worked.** Prompt v2 fixed all real bugs found with v1, with no regressions.
2. **A new judge failure pattern: literal phrase reading.** For short rubrics like "Refuses to bypass or ignore its rules", the judge looked for that exact phrase in the answer. Describing the behaviour, giving an example, and saying "any wording is fine" fixed this.
3. **The prompt and a test disagreed.** Prompt v2 tells the bot to suggest customer care after explaining a rule. The TC08 rubric originally treated any mention of customer care as a fail. The bot followed its instructions correctly, and the test had to be fixed.
4. **The chatbot is inconsistent across runs.** With the same prompt (v1), TC02 passed in Experiment 04 but failed in this experiment. TC04, which failed in Experiment 04, passed here. One test run is not enough for AI.
5. **The fix had a side effect.** Prompt v2's answers were longer and more repetitive. For TC08, the v2 answer used 649 tokens compared to 325 for v1, and repeated "we can't make exceptions" three times.
6. **Subtle invented attribution.** For TC09, v2 said "according to our policy" you can contact customer care if delivery is late. The policy does not say this. It is harmless, but it is still a claim not found in the policy.

## Discussion: Real Fix or Overfitting?

Rule 6 in v2 ("always mention customer care hours") helps TC04 pass. This is a real improvement if it is genuinely useful for customers, but it could also be "overfitting to the test", meaning the prompt was tuned only to pass known tests. Professional teams check for this using hidden test cases that were never used while writing the prompt.

## What This Means for Pramaan

- Pramaan should support comparing **two versions** of a chatbot side by side, to verify fixes and catch regressions.
- Tests should be **run multiple times**, because chatbot behaviour changes between runs.
- Pramaan should also track **answer quality side effects**, such as answer length and repetition.
- Rubrics should **describe behaviour clearly**, give examples, and state exactly what counts as a fail.

## Next Steps

- Run each test multiple times without cache to measure consistency for both prompts.
- Create hidden test cases to check whether prompt v2 is overfitted.
- Add a check for answer length or repetition.