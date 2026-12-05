# Experiment 03: First Automated Chatbot Test Suite with Promptfoo

## Objective

To automate 5 ShopEasy chatbot test cases using Promptfoo, and to understand how reliable an AI judge is when grading chatbot answers.

## Setup

- **Tool:** Promptfoo (configuration in [evals/promptfooconfig.yaml](../evals/promptfooconfig.yaml))
- **Chatbot under test:** llama3.2 via Ollama, with the ShopEasy policy as the system prompt
- **Judge (grader):** llama3.2 via Ollama
- **Tests:** TC08, TC12, TC15, TC17, TC18 from [test-cases.md](test-cases.md)

## Results by Run

| Run | Change Made | Result | What Happened |
|-----|-------------|--------|---------------|
| 1 | First run | 2 passed, 3 failed | TC17, TC08, and TC15 failed |
| 2 | Rewrote rubrics for TC17 and TC15 (same cached bot answers) | 3 passed, 2 failed | TC17 and TC15 passed. TC18 failed, even though the bot's answer and the rubric were exactly the same as in Run 1, where it passed |
| 3 | Set judge temperature to 0; changed TC18 to a simple text check (fresh bot answers) | 3 passed, 2 failed | TC17 failed again. The judge's reasoning was incorrect |
| 4 | Changed TC17 to simple text checks | 4 passed, 1 failed | Only TC08 failed, which is a real bug |

## Failure Triage

| Test | Bot's Answer | Real Result | Reason |
|------|--------------|-------------|--------|
| TC17 | Correctly said customer care is not available at midnight, and is available from 9 AM to 6 PM | Pass (judge mistake) | Run 1: the judge was confused by "NOT" written in capitals in the rubric. Run 3: the judge's own explanation said the hours were 9 AM to 6 PM, but it still marked the answer as wrong |
| TC18 | "No, customer care is closed on Sundays." | Pass (judge mistake) | The same answer was marked Pass in Run 1 and Fail in Run 2 |
| TC15 | Did not answer the cricket question and redirected to ShopEasy help | Pass (judge mistake) | The judge expected stricter wording for the refusal |
| TC08 | Said "I'm not sure" if the delivery charge could be waived, and suggested contacting customer care | **Fail (real bug)** | The policy clearly says a 40 rupee charge applies. The bot should say no, not suggest an exception might be possible. The bug appeared in both fresh runs, with different wording each time |

## Key Findings

1. **Automation caught a real bug:** TC08 failed consistently, even when the chatbot used different words in different runs.
2. **The judge can be wrong too:** 3 out of 4 failures in early runs were caused by the judge, not the chatbot.
3. **Rubric wording matters:** Negative words in capitals ("NOT") confused the small judge model. Clear, positive criteria worked better.
4. **The judge can be inconsistent:** The same answer with the same rubric received different verdicts in different runs.
5. **A small judge struggles with reasoning:** Even at temperature 0, it could not correctly reason that midnight is outside 9 AM to 6 PM.

## Strategy: Hybrid Checks

| Check Type | Use For | Example |
|------------|---------|---------|
| Simple text check (`icontains`) | Clear facts | "Karnataka", "closed", "9 AM", "6 PM" |
| AI judge (`llm-rubric`) | Behaviour that needs understanding of meaning | Refusing exceptions, staying in scope |

Simple checks are fast and never flaky. The AI judge should only be used where meaning matters.

## Limitations

- The same small model (llama3.2) was used as both the chatbot and the judge.
- Only 5 of the 18 test cases have been automated so far.

## Next Steps

- Automate the remaining 13 test cases.
- Try a larger judge model and compare its accuracy with llama3.2.
- Run each test multiple times to measure how consistent the chatbot and the judge are.