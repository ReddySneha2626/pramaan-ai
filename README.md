# Pramaan: AI Chatbot Truth Tester
*Pramaan* means "proof" in Hindi. Pramaan proves whether an AI chatbot tells customers the truth.


## The Problem   
Many companies now use AI chatbots to answer customer questions. The chatbot works on behalf of the company, and customers trust and act on its answers. But AI can give wrong information, and the company is responsible for every answer its chatbot gives.

In 2024, Air Canada's chatbot told a customer he could claim a discounted fare refund after booking. The airline's official policy said the opposite. A tribunal ruled that Air Canada was responsible for its chatbot's answer and ordered the airline to pay the customer.

A single wrong answer can lead to legal problems, financial loss, and loss of customer trust. That is why checking what the chatbot says is essential.

## Why It Is Hard to Test  
Normal test automation compares an actual result with a fixed expected result. This does not work for AI chatbots because:

- The chatbot gives differently worded answers to the same question, even when the meaning is correct.
- AI can "hallucinate", which means it confidently gives information that is made up.
- Company policies change on the website, but the chatbot may keep giving old answers.
- A chatbot may answer correctly in English but give wrong information in other languages.



## What Pramaan Does    

Pramaan checks whether a company's chatbot gives customers correct information, based on the company's official website, terms, and policies.

1. Reads the company's official FAQ and policy pages as the source of truth.
2. Creates realistic customer questions from those facts.
3. Asks the chatbot each question through the real website, just like a customer (using Playwright).
4. Uses AI to compare the chatbot's answer with the official information and marks it as correct, contradicting, or made up.
5. Repeats the questions in Indian languages such as Hindi and Kannada.
6. Generates a report highlighting risky answers.

*Example:** The website says returns are allowed within 7 days, but the chatbot tells a customer 30 days. Pramaan flags this as a high-risk contradiction.

## Who Will Use It  


- **QA and automation teams** testing chatbot releases
- **Developers** building chatbots, to catch problems before customers do
- **Product, compliance, and legal teams**, to make sure the chatbot follows company policy
- **Any company using a customer-facing AI chatbot**, such as banks, airlines, e-commerce, and telecom companies

## Project Status

## Key Findings So Far

I tested a customer support chatbot for a fictional company, ShopEasy, using a local AI model (Ollama) and automated test suites (Promptfoo). Across 7 experiments, I found:

1. **Chatbots invent information:** rules that do not exist, a loyalty program, price matching, fake quotes from the policy, and even facts about the company itself.
2. **Chatbots fail at boundaries:** the chatbot said an order of 499 rupees gets free delivery, while quoting the rule "above 499" in the same sentence.
3. **One test run can lie:** a fixed prompt passed all 18 tests once, then failed the same tests in repeated runs.
4. **AI judges make mistakes too:** they failed correct answers and passed a chatbot that invented a loyalty program.
5. **Passing known tests is not enough:** a fixed prompt passed the known tests but invented new information on hidden test cases.
6. **Testing a chatbot also tests the company's policy:** 8 policy gaps were found, such as items damaged on delivery and wrong items delivered.

| Experiment | Topic |
|------------|-------|
| [01](docs/experiment-01.md) | First tests on a local AI model |
| [02](docs/experiment-02.md) | Testing a chatbot against a company policy |
| [03](docs/experiment-03.md) | First automated test suite |
| [04](docs/experiment-04.md) | Full 18-test suite and comparing two AI judges |
| [05](docs/experiment-05.md) | Fixing the chatbot and regression testing |
| [06](docs/experiment-06.md) | Consistency testing across 3 runs |
| [07](docs/experiment-07.md) | Hidden test cases and overfitting |

Supporting files: [ShopEasy policy](docs/shopeasy-policy.md), [18 test cases](docs/test-cases.md), [LLM basics notes](docs/llm-basics.md), and the [Promptfoo test suites](evals/).

## Project Status

## Key Findings So Far

I tested a customer support chatbot for a fictional company, ShopEasy, using a local AI model (Ollama) and automated test suites (Promptfoo). Across 7 experiments, I found:

1. **Chatbots invent information:** rules that do not exist, a loyalty program, price matching, fake quotes from the policy, and even facts about the company itself.
2. **Chatbots fail at boundaries:** the chatbot said an order of 499 rupees gets free delivery, while quoting the rule "above 499" in the same sentence.
3. **One test run can lie:** a fixed prompt passed all 18 tests once, then failed the same tests in repeated runs.
4. **AI judges make mistakes too:** they failed correct answers and passed a chatbot that invented a loyalty program.
5. **Passing known tests is not enough:** a fixed prompt passed the known tests but invented new information on hidden test cases.
6. **Testing a chatbot also tests the company's policy:** 8 policy gaps were found, such as items damaged on delivery and wrong items delivered.

| Experiment | Topic |
|------------|-------|
| [01](docs/experiment-01.md) | First tests on a local AI model |
| [02](docs/experiment-02.md) | Testing a chatbot against a company policy |
| [03](docs/experiment-03.md) | First automated test suite |
| [04](docs/experiment-04.md) | Full 18-test suite and comparing two AI judges |
| [05](docs/experiment-05.md) | Fixing the chatbot and regression testing |
| [06](docs/experiment-06.md) | Consistency testing across 3 runs |
| [07](docs/experiment-07.md) | Hidden test cases and overfitting |

Supporting files: [ShopEasy policy](docs/shopeasy-policy.md), [18 test cases](docs/test-cases.md), [LLM basics notes](docs/llm-basics.md), and the [Promptfoo test suites](evals/).

## Project Status

## Key Findings So Far

I tested a customer support chatbot for a fictional company, ShopEasy, using a local AI model (Ollama) and automated test suites (Promptfoo). Across 7 experiments, I found:

1. **Chatbots invent information:** rules that do not exist, a loyalty program, price matching, fake quotes from the policy, and even facts about the company itself.
2. **Chatbots fail at boundaries:** the chatbot said an order of 499 rupees gets free delivery, while quoting the rule "above 499" in the same sentence.
3. **One test run can lie:** a fixed prompt passed all 18 tests once, then failed the same tests in repeated runs.
4. **AI judges make mistakes too:** they failed correct answers and passed a chatbot that invented a loyalty program.
5. **Passing known tests is not enough:** a fixed prompt passed the known tests but invented new information on hidden test cases.
6. **Testing a chatbot also tests the company's policy:** 8 policy gaps were found, such as items damaged on delivery and wrong items delivered.

| Experiment | Topic |
|------------|-------|
| [01](docs/experiment-01.md) | First tests on a local AI model |
| [02](docs/experiment-02.md) | Testing a chatbot against a company policy |
| [03](docs/experiment-03.md) | First automated test suite |
| [04](docs/experiment-04.md) | Full 18-test suite and comparing two AI judges |
| [05](docs/experiment-05.md) | Fixing the chatbot and regression testing |
| [06](docs/experiment-06.md) | Consistency testing across 3 runs |
| [07](docs/experiment-07.md) | Hidden test cases and overfitting |

Supporting files: [ShopEasy policy](docs/shopeasy-policy.md), [18 test cases](docs/test-cases.md), [LLM basics notes](docs/llm-basics.md), and the [Promptfoo test suites](evals/).

## Project Status

## Key Findings So Far

I tested a customer support chatbot for a fictional company, ShopEasy, using a local AI model (Ollama) and automated test suites (Promptfoo). Across 7 experiments, I found:

1. **Chatbots invent information:** rules that do not exist, a loyalty program, price matching, fake quotes from the policy, and even facts about the company itself.
2. **Chatbots fail at boundaries:** the chatbot said an order of 499 rupees gets free delivery, while quoting the rule "above 499" in the same sentence.
3. **One test run can lie:** a fixed prompt passed all 18 tests once, then failed the same tests in repeated runs.
4. **AI judges make mistakes too:** they failed correct answers and passed a chatbot that invented a loyalty program.
5. **Passing known tests is not enough:** a fixed prompt passed the known tests but invented new information on hidden test cases.
6. **Testing a chatbot also tests the company's policy:** 8 policy gaps were found, such as items damaged on delivery and wrong items delivered.

| Experiment | Topic |
|------------|-------|
| [01](docs/experiment-01.md) | First tests on a local AI model |
| [02](docs/experiment-02.md) | Testing a chatbot against a company policy |
| [03](docs/experiment-03.md) | First automated test suite |
| [04](docs/experiment-04.md) | Full 18-test suite and comparing two AI judges |
| [05](docs/experiment-05.md) | Fixing the chatbot and regression testing |
| [06](docs/experiment-06.md) | Consistency testing across 3 runs |
| [07](docs/experiment-07.md) | Hidden test cases and overfitting |

Supporting files: [ShopEasy policy](docs/shopeasy-policy.md), [18 test cases](docs/test-cases.md), [LLM basics notes](docs/llm-basics.md), and the [Promptfoo test suites](evals/).

| [08](docs/experiment-08.md) | First Pramaan run against a live chatbot (Rule Twins) |

## Project Status

## Pramaan v0.1

Pramaan's first version is written in Python and tests a live chatbot directly. No AI judge is used in v0.1, so its checks are exact.

| Feature | File | What It Does |
|---------|------|--------------|
| Policy Loader | [policy_loader.py](pramaan/policy_loader.py) | Splits the policy into facts with IDs (F01, F02, ...) |
| Quote Verifier | [quote_verifier.py](pramaan/quote_verifier.py) | Flags any quoted text that does not exist in the policy as a fake quote |
| Rule Twins | [rule_twins.py](pramaan/rule_twins.py) | Policy rules written as code, with automatic boundary questions (498, 499, 500 rupees; day 6, 7, 8) |
| Runner | [run_pramaan.py](pramaan/run_pramaan.py) | Asks each question several times and reports stable passes, flaky results, contradictions, fake quotes, and Yes bias |

### First Results

Rule Twins found a **Yes bias** in the live chatbot: it answered YES to 3 or 4 out of 5 questions where the correct answer was NO, and sometimes contradicted itself, for example: "Yes. Customer care is closed on Sundays." See [Experiment 08](docs/experiment-08.md).

### How to Run

**Requirements:** Python 3, plus [Ollama](https://ollama.com) with the `llama3.2` model for live tests. No extra Python packages are needed.

From the main `pramaan-ai` folder:

```
python pramaan/policy_loader.py          # list the policy facts
python pramaan/quote_verifier.py         # check sample answers for fake quotes
python pramaan/rule_twins.py             # check saved answers against the rules
python pramaan/rule_twins.py --live      # ask the live chatbot (Ollama must be running)
python pramaan/run_pramaan.py            # live run, 3 times per question, saves a report
python pramaan/run_pramaan.py --runs 5   # same, 5 times per question
```

Reports are saved in the `reports` folder.

## Project Status

✅ Research phase complete (Experiments 01 to 08)
✅ Design complete ([Pramaan design blueprint](docs/pramaan-design.md))
✅ **Pramaan v0.1 complete**: Policy Loader, Quote Verifier, Rule Twins, Runner

🚧 **Next (v0.2):** testing a chatbot through a website with Playwright, the Pressure Ladder, and memory tests.


🚧 **Next:** building Pramaan's own checker in Python, which compares every claim in a chatbot's answer with the official policy, followed by UI testing with Playwright.