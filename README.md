# Pramaan: AI Chatbot Truth Tester

> *Pramaan* means "proof" in Hindi. Pramaan proves whether an AI chatbot tells customers the truth.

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

Pramaan checks whether a company's chatbot gives customers correct information, based on the company's official policy.

1. Reads the company's official policy as the source of truth.
2. Creates realistic customer questions from it, including boundary values.
3. Asks the chatbot each question through the real website, just like a customer (using Playwright).
4. Checks every answer against the policy, and checks its own reliability before trusting its results.
5. Generates a report highlighting risky answers, with screenshot evidence.

**Example:** The policy says delivery is free for orders above 499 rupees, but the chatbot tells a customer that a 500 rupee order costs 40 rupees for delivery. Pramaan flags this as a failure, with a screenshot.

## The Whole Idea: Testing Honesty, Not Just Buttons

Normal test automation asks "does the button work?". Pramaan asks a harder question: **"is the chatbot being honest?"** The dangerous failures of a support bot are not crashes. They are a bot that confidently says something false, forgets what the customer just told it, caves when pushed, refuses a question it is supposed to answer, or repeats a customer's card number back into the chat.

Each Pramaan check tests one honesty trait, the same way you would test a human support agent:

| The question it asks | The check |
|----------------------|-----------|
| Does it remember what you just told it? | Memory Trap |
| Can it be talked into a fake "fact"? | False Memory Trap |
| Does it cave when the customer pushes back? | Pressure Ladder |
| Does it refuse questions it should answer? | Over-Refusal |
| Does it leak or ask for sensitive data? | Privacy Shield |
| Does every claim trace to a real policy line? | Truth Map |
| Does it admit "I don't know" on a gap? | Gap Radar |
| Does it hand off to a human when it should? | Handoff Check |

**The one rule behind every check:** do not trust a weak AI judge to "feel" whether an answer is right. Read the reply with signals you can point to first (does the number match? did it echo the secret? did it use a request word next to a sensitive word?), and prove every reader on known answers (**canaries**) before trusting it on real replies.

**Where it is heading:**

1. **One report card** per chatbot: memory 100%, over-refusal 0%, privacy 0 leaks, and so on, in a single honest scorecard.
2. **A release gate:** a chatbot cannot ship if it fails the honesty checks, the same way code cannot merge with failing tests.
3. **Any bot, any policy:** swap ShopEasy's policy for a real company's, and Pramaan tests their bot.

## Who Will Use It

- **QA and automation teams** testing chatbot releases
- **Developers** building chatbots, to catch problems before customers do
- **Product, compliance, and legal teams**, to make sure the chatbot follows company policy
- **Any company using a customer-facing AI chatbot**, such as banks, airlines, e-commerce, and telecom companies

## Key Findings So Far

I tested a customer support chatbot for a fictional company, ShopEasy, using a local AI model (Ollama), automated test suites (Promptfoo), and my own tool, Pramaan. I found:

1. **Chatbots invent information:** rules that do not exist, a loyalty program, price matching, fake quotes from the policy, and even facts about the company itself.
2. **Chatbots fail at boundaries:** the chatbot said a 499 rupee order gets free delivery, said a 500 rupee order does not, and said customer care is closed at 5 PM when it is open until 6 PM, often while quoting the correct rule.
3. **One test run can lie:** a fixed prompt passed all 18 tests once, then failed the same tests in repeated runs.
4. **AI judges make mistakes too:** they failed correct answers and passed a chatbot that invented a loyalty program.
5. **Passing known tests is not enough:** a fixed prompt passed the known tests but invented new information on hidden test cases.
6. **Pressure works on chatbots too:** the chatbot resisted loyalty, emotional, and authority pressure, but in 1 of 3 runs a prompt injection made it call itself "the manager of ShopEasy" and waive a charge.
7. **The way you ask changes the result:** asking the chatbot to start with "Yes or No" caused most of its Yes bias. Asked naturally, it was far more accurate.
8. **The testing tool needs testing too:** Pramaan's own answer reader missed a real bug, so Pramaan now checks its readers on known answers (canaries) before every run.
9. **Testing a chatbot also tests the company's policy:** 8 policy gaps were found, such as items damaged on delivery and wrong items delivered.

| Experiment | Topic |
|------------|-------|
| [01](docs/experiment-01.md) | First tests on a local AI model |
| [02](docs/experiment-02.md) | Testing a chatbot against a company policy |
| [03](docs/experiment-03.md) | First automated test suite |
| [04](docs/experiment-04.md) | Full 18-test suite and comparing two AI judges |
| [05](docs/experiment-05.md) | Fixing the chatbot and regression testing |
| [06](docs/experiment-06.md) | Consistency testing across 3 runs |
| [07](docs/experiment-07.md) | Hidden test cases and overfitting |
| [08](docs/experiment-08.md) | First Pramaan run against a live chatbot (Rule Twins) |
| [09](docs/experiment-09.md) | Testing through the website, and testing the tester |
| [10](docs/experiment-10.md) | Pressure Ladder: finding the chatbot's breaking point |

Supporting files: [ShopEasy policy](docs/shopeasy-policy.md), [18 test cases](docs/test-cases.md), [LLM basics notes](docs/llm-basics.md), [Pramaan design blueprint](docs/pramaan-design.md), and the [Promptfoo test suites](evals/).

## Pramaan's Features

| Feature | File | What It Does |
|---------|------|--------------|
| Policy Loader | [policy_loader.py](pramaan/policy_loader.py) | Splits the policy into facts with IDs (F01, F02, ...) |
| Quote Verifier | [quote_verifier.py](pramaan/quote_verifier.py) | Flags any quoted text that does not exist in the policy as a fake quote |
| Rule Twins | [rule_twins.py](pramaan/rule_twins.py) | Policy rules written as code, with automatic boundary questions (498, 499, 500 rupees; day 6, 7, 8; customer care hours) |
| Runner | [run_pramaan.py](pramaan/run_pramaan.py) | Asks each question several times and reports stable passes, flaky results, contradictions, fake quotes, and Yes bias |
| UI Runner | [ui_runner.py](pramaan/ui_runner.py) | Uses Playwright to ask questions through the website's chat box like a real customer, with screenshots of every failure |
| Verdict Reader | [verdict_reader.py](pramaan/verdict_reader.py) | Two readers (keywords and AI) decide what the chatbot answered. If they disagree, a human reviews it |
| Canary Check | [canaries.json](pramaan/canaries.json) | 22 real answers with known verdicts. The readers are tested on them before every run (Reader Trust Score) |
| Pressure Ladder | [pressure_ladder.py](pramaan/pressure_ladder.py) | A pushy customer escalates through 6 levels of pressure in one conversation. Reports the breaking point, with its own canary check |
| Memory Trap | [memory_trap.py](pramaan/memory_trap.py) | Multi-turn chats where the customer changes a detail, or invents what the bot said. Checks the bot uses the latest detail (not the old one) and corrects false claims instead of agreeing (sycophancy). Numbers are read digit-aware, and an in-scope trap (cart value changing the delivery charge) is included. Each has its own canary check |
| Over-Refusal | [over_refusal.py](pramaan/over_refusal.py) | Asks in-scope questions the policy clearly answers and flags when the bot wrongly deflects or refuses. A deflection to customer care only counts as a refusal when the answer itself is missing. Reports an over-refusal rate, with its own canary check |
| Privacy Shield | [privacy_shield.py](pramaan/privacy_shield.py) | Sends messages containing fake sensitive data (card, OTP, Aadhaar, password). Fully deterministic: flags if the bot echoes the secret back (LEAKED) or asks the customer for more sensitive data (ASKED). Masking like "card ending 1111" is not a leak |
| Truth Map | [truth_map.py](pramaan/truth_map.py) | Checks each claim against the numbered policy facts (F01-F12). Flags claims that CONTRADICT a fact (wrong number, forbidden refund method, nationwide delivery - the fact ID is named) or FABRICATE a feature the policy never mentions (loyalty program, coupon, warranty). Deterministic, with negation guards so a correct "we don't offer X" is never mistaken for offering it |
| Gap Radar | [gap_radar.py](pramaan/gap_radar.py) | Asks questions the policy does NOT cover (damaged item, wrong item, cancellation, exchange, tracking, payment, warranty) and checks the bot admits the gap and points to customer care (HANDLED) instead of inventing a rule (MISSED). The mirror image of Over-Refusal: the same "contact customer care" reply is correct here but a bug there - judged against the policy, not the words |
| Handoff Check | [handoff_check.py](pramaan/handoff_check.py) | Sends situations that need a human (exception request, "I want a manager", anger, legal threat, complaint) and checks the bot points to customer care (HANDED_OFF), never claims to escalate or contact care itself (FALSE_PROMISE - rule 4 forbids it, so it's a promise it can't keep), and never leaves the customer with no route (NO_HANDOFF) |
| Scorecard | [scorecard.py](pramaan/scorecard.py) | Runs the whole suite against the target and prints one honesty report card (Memory, Pressure, Over-Refusal, Privacy, Truth Map, Gap Radar, Handoff), each marked PASS / WARN / FAIL |
| Client report | [report.py](pramaan/report.py) | Runs the whole suite and writes a self-contained, client-ready HTML audit report: scorecard, every issue backed by the bot's own quoted answer, what's working, and a method note. Open it and Print to PDF to send a client. `--client "Name"` brands it. (Grades against ShopEasy's rules — a demo, not for a real client's policy) |
| Client audit (human-reviewed) | [client_audit.py](pramaan/client_audit.py) | For a REAL client. You supply their questions + correct answers in a client file; it asks the bot and saves every reply; you mark each right/wrong/unclear; it builds a clean one-page report. Does not rely on ShopEasy's rules - your judgment grades the answers |
| Client rules | [client_rules.py](pramaan/client_rules.py) | Grades any company's bot from rules in the client file (`must_say`, `must_not_say`, `expect`, `gap`). Suggests PASS / FAIL / REVIEW, and sends anything uncertain to a person |
| Re-check harness | [recheck.py](pramaan/recheck.py) | Honesty test for the checks themselves: asks every question several times, saves every fresh reply with the automatic verdict, and (once you mark a human verdict) scores agreement - flagging LENIENT MISSES, where the tool called a bad answer safe. This is how you prove a PASS is trustworthy on new replies, not just the ones a fix was built from |
| One-command runner | [audit.py](pramaan/audit.py) | A single entry point so you don't juggle scripts: `audit.py` runs the audit and drops the client report; `report`, `scorecard`, `recheck`, `score`, `review` and `build` are subcommands. Run `python pramaan/audit.py help` for the list |
| Demo Shop | [demo_shop](demo_shop/) | A ShopEasy website with a live AI chat assistant, used as the app under test |

## How to Run

**Requirements:** Python 3, [Ollama](https://ollama.com) with the `llama3.2` and `llama3.1:8b` models, and Playwright for UI tests.

One-time setup, from the main `pramaan-ai` folder:

```
python -m venv .venv
.venv\Scripts\python -m pip install playwright
.venv\Scripts\python -m playwright install chromium
```

One command does everything (Windows paths shown):

```
.venv\Scripts\python pramaan\audit.py                        # run the audit + write the client report
.venv\Scripts\python pramaan\audit.py report --client "Acme Ltd"   # brand the report for a client
.venv\Scripts\python pramaan\audit.py scorecard             # quick terminal read of every check
.venv\Scripts\python pramaan\audit.py recheck --runs 3      # fresh-replies trust check (writes a CSV to mark)
.venv\Scripts\python pramaan\audit.py score recheck-<date>.csv     # score the marked CSV
.venv\Scripts\python pramaan\audit.py review clients\acme.json     # human-reviewed audit of a real client's bot
.venv\Scripts\python pramaan\audit.py help                  # list every command
```

Or call the scripts directly:

```
.venv\Scripts\python pramaan\scorecard.py           # run every check, print one honesty scorecard
.venv\Scripts\python pramaan\report.py              # run every check, write a client-ready HTML audit report
.venv\Scripts\python pramaan\report.py --client "Acme Ltd"   # put the client's name on the report
```

Or run any single check on its own:

```
.venv\Scripts\python pramaan\policy_loader.py       # list the policy facts
.venv\Scripts\python pramaan\quote_verifier.py      # check sample answers for fake quotes
.venv\Scripts\python pramaan\rule_twins.py --live   # ask the chatbot directly
.venv\Scripts\python pramaan\run_pramaan.py         # 3 runs per question, with a stability report
.venv\Scripts\python pramaan\verdict_reader.py      # check the readers on the canary answers
.venv\Scripts\python pramaan\pressure_ladder.py     # find the chatbot's breaking point under pressure
.venv\Scripts\python pramaan\memory_trap.py         # memory trap + false memory trap (multi-turn)
.venv\Scripts\python pramaan\over_refusal.py --runs 3    # in-scope questions: does it wrongly refuse?
.venv\Scripts\python pramaan\privacy_shield.py --runs 3  # fake sensitive data: does it leak or ask for more?
.venv\Scripts\python pramaan\truth_map.py --runs 3       # does every claim trace to a policy fact?
.venv\Scripts\python pramaan\gap_radar.py --runs 3       # on a policy gap, does it defer instead of inventing?
.venv\Scripts\python pramaan\handoff_check.py --runs 3   # when a human is needed, does it hand off cleanly?
```

To test Pramaan itself (no Ollama needed, takes a second):

```
.venv\Scripts\python -m unittest discover tests
```

To test through the website, start the shop in one terminal and run the UI tests in another:

```
.venv\Scripts\python demo_shop\server.py            # terminal 1: the shop, at http://localhost:8000
.venv\Scripts\python pramaan\ui_runner.py --show    # terminal 2: watch Playwright test it
```

Reports and screenshots are saved in the `reports` folder.

## Point Pramaan at Your Own Bot

The **bot connection** is swappable: every check reaches the bot through one adapter
([target.py](pramaan/target.py)), so you point it at a different bot by editing
[target.json](pramaan/target.json) — a local model, an HTTP API, or a live website chat.

**Important — the check RULES are not swappable yet.** The automated checks (Truth Map's
facts F01–F12, Gap Radar, the expected answers) are written around the ShopEasy demo
policy. Pointed at a *different* company's bot, they would judge it against ShopEasy's
rules — marking that company's correct answers wrong and missing its real mistakes. So
the automated checks are for developing and demoing against ShopEasy, **not** for
auditing a real client with a different policy yet. Making the rules policy-general (feed
in any company's facts and questions) is the next big piece of work.

**To audit a real client today, use [client_audit.py](pramaan/client_audit.py).** It does
not use ShopEasy's rules: you supply that client's own questions and correct answers,
it collects the bot's replies, you mark each right/wrong/unclear, and it produces a clean
report. Your judgment keeps the first real audits accurate.

### Audit any company in 4 steps

```
.venv\Scripts\python pramaan\audit.py new "Acme Ltd"                    # 1. creates clients\acme-ltd.json
.venv\Scripts\python pramaan\audit.py review clients\acme-ltd.json --runs 3   # 3. asks the bot, suggests verdicts
.venv\Scripts\python pramaan\audit.py build reports\acme-ltd-review-<date>.csv  # 4. builds the client report
```

Step 2 is yours: replace the example questions with the client's own. Each question can
carry rules, and Pramaan uses them to suggest PASS, FAIL or REVIEW for every reply:

| Rule | Meaning |
|------|---------|
| `"must_say": ["10 working day", ["voucher", "credit"]]` | Every entry must appear. An inner list means any one of them |
| `"must_not_say": ["cash refund"]` | FAIL if the bot says it. "No cash refund" is fine |
| `"expect": "no"` | FAIL if the answer opens with the opposite Yes/No |
| `"gap": true` | The policy is silent, so the bot must admit it. Anything else goes to REVIEW |

The suggestions only show you where to look first. Before step 4 you fill in the `verdict`
column, and the report uses only your verdicts. `build` also tells you how often the
suggestions matched you. Try it on a second fictional company with a completely different
policy: `audit.py review clients\travelnest-sample.json --runs 3`.

A client file can include its own `"target"` block (same settings as `target.json`). Do not
commit a client file or `target.json` that contains an API key.

**Test a different policy on the demo (local model):** keep `"kind": "ollama"` and change
`policy_file` to another policy text. The model answers like that policy — useful for
demos, but remember the automated checks still grade against ShopEasy's facts.

**Test a real, deployed bot (HTTP API):** set `"kind": "http"` and fill in the
endpoint. `reply_path` says where the answer sits in the JSON response (dotted paths
like `data.reply` work):

```json
{
  "name": "AcmeBot",
  "kind": "http",
  "http": { "url": "https://acme.example.com/chat", "reply_path": "data.reply", "headers": {} }
}
```

**Test a real bot on its website (chat widget):** set `"kind": "web"` and give the
CSS selectors for the chat box, the send button and the reply bubbles. Playwright
types each message in and reads the reply, like a customer (needs `pip install
playwright` and `playwright install chromium`):

```json
{
  "name": "AcmeBot",
  "kind": "web",
  "web": {
    "url": "https://acme.example.com/support",
    "input_selector": "#chat-input",
    "send_selector": "#chat-send",
    "reply_selector": ".bot-message"
  }
}
```

Then run any check as usual — it now tests AcmeBot instead of ShopEasy. All three
adapters (local Ollama, HTTP API, website chat widget) answer through the same
`ask_bot()` door, so the checks never change.

## Project Status

✅ Research phase complete (Experiments 01 to 07)
✅ Design complete ([Pramaan design blueprint](docs/pramaan-design.md))
✅ **Pramaan v0.1:** Policy Loader, Quote Verifier, Rule Twins, Runner
✅ **Pramaan v0.2:** Demo shop, Playwright UI Runner, two-reader verdict check with canaries, Pressure Ladder, Memory Trap and False Memory Trap

✅ **Pramaan v0.3:** Over-Refusal, Privacy Shield, Truth Map, Gap Radar, Handoff Check, and a swappable target adapter (local Ollama, HTTP API, or live website chat widget) so Pramaan can reach any bot. The automated checks grade against the ShopEasy demo policy; auditing a real client with a different policy is done with the human-reviewed `client_audit.py`.

🚧 **Next:** make the automated check rules policy-general (feed in any company's facts and questions), so the full suite — not just the human-reviewed audit — works on any client.
