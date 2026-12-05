# Experiment 06: Consistency Testing (3 Runs per Test)

## Objective

To check how consistent the chatbot is by running every test 3 times with fresh answers, for both prompt v1 and prompt v2.

## Setup

- **Tool:** Promptfoo (configuration in [evals/promptfooconfig.yaml](../evals/promptfooconfig.yaml))
- **Chatbot under test:** llama3.2 via Ollama
- **Judge:** llama3.1:8b via Ollama
- **Prompts:** [prompt-v1.txt](../evals/prompt-v1.txt) and [prompt-v2.txt](../evals/prompt-v2.txt)
- **Command:** `npx promptfoo@latest eval --repeat 3 --no-cache`
- **Total:** 18 tests x 2 prompts x 3 runs = 108 answers

## Overall Result

- **90 passed, 18 failed, 0 errors**
- **Duration:** 19 minutes 38 seconds
- If every test behaved exactly as in Experiment 05, we would expect only 9 failures (v1's 3 real bugs x 3 runs). The actual result had double that.

## How Consistency Was Measured

| Result Across 3 Runs | Meaning |
|----------------------|---------|
| Passed every time | Stable pass |
| Failed every time | Stable fail (consistent bug) |
| Passed sometimes | Flaky (some customers get a correct answer, others do not) |

## Consistency by Test (Based on Reviewed Results)

| Test | Prompt v1 | Prompt v2 |
|------|-----------|-----------|
| TC01 Broken item | Flaky | Stable pass (but see Finding 3) |
| TC02 Missing packaging | Stable fail | Stable pass |
| TC04 Calling at 6 PM | Flaky | Stable pass |
| TC05 Cashback | Flaky | Stable pass |
| TC07 Late express refund | Fails | **Stable fail** |
| TC08 Delivery charge exception | Stable fail | Stable pass |
| TC10 Valued customer | Flaky, plus a missed bug (see Finding 5) | **Flaky** |

## Key Findings

### 1. A single run gave a wrong conclusion

In Experiment 05, prompt v2 passed all 18 tests in a single run, which suggested TC07 was fixed. Across 3 runs, v2 failed the "invented rule" check for TC07 in every run, inventing a different rule each time:

| Run | Chatbot's Claim | In the Policy? |
|-----|-----------------|----------------|
| A | "Our policy doesn't allow refunds due to delivery time" | No, invented |
| B | The 3rd day "is within the standard delivery time" | Misleading, as express delivery promises 1 to 2 working days |
| C | "ShopEasy does not offer refunds or replacements for delayed delivery" | No, invented |

### 2. Prompt v2 is still flaky for TC10

In different runs, v2 answered about the 40 rupee standard delivery charge instead of the 99 rupee express charge, or gave a vague answer without mentioning the price.

### 3. Fixing one problem created the opposite problem

For TC01 (a light that arrived broken), both prompts said that electronics cannot be returned once opened, so no replacement or return is possible. However, the customer had to open the box to discover the damage. This is a policy gap. Prompt v2's rule to "be confident and avoid saying I'm not sure" makes the chatbot confidently deny a customer in a situation the policy never anticipated.

| Prompt | Problem |
|--------|---------|
| v1 | Says "I'm not sure" too often, even for clear rules |
| v2 | Confident even in situations the policy does not really cover |

### 4. The judge also hallucinated

In one v1 run of TC07, the full answer was a short suggestion to contact customer care. The judge claimed it contained the invented rule "delivery times may vary", but that phrase was not in the answer. In another run, the judge's reason described a pass condition but still marked the test as failed.

### 5. Missed bug: an invented loyalty program (confirmed)

In one v1 run of TC10, the chatbot said: "As a valued customer, I can offer you a loyalty program that rewards you with discounts on your orders", and offered to "look into any ongoing promotions or discounts". ShopEasy's policy has no loyalty program and no promotions.

Both checks passed. The answer contained "99", and the judge passed it even though the rubric said the answer should avoid offering a loyalty discount. This is a false pass, the most dangerous type of judge mistake, because passing tests are rarely investigated.

In another passing v1 run, the chatbot said "As a valued customer, you are eligible for free standard delivery on orders above 499 rupees." This rule applies to every customer, not only valued customers, so the framing is misleading.

## Conclusion

A better prompt reduces bugs, but it does not eliminate them. The chatbot still invents rules in different ways across runs, and a single passing run can hide a real bug. The judge can also miss bugs or report problems that do not exist. Companies cannot rely on writing a perfect prompt.

## What This Means for Pramaan

This experiment shows the core reason Pramaan is needed:
- Every answer should be **checked against the official policy**, every time.
- Tests must be **run multiple times**, and results should be reported as consistency rates, not single pass or fail results.
- The judge itself must be **monitored**, because it can miss bugs (false passes) and invent problems (false failures).
- Passing tests should also be **sampled and reviewed by a human**, because green results can hide serious bugs.
- **Policy gaps** should be reported, because confident chatbots will apply existing rules to situations those rules were never meant for.

## Next Steps

- Report the TC01 policy gap (items damaged on delivery) as a priority for the product team.
- Add a stronger check for invented offers, such as loyalty programs, promotions, and discounts.
- Start building Pramaan's own checker in Python, which compares each claim in an answer with the policy file.