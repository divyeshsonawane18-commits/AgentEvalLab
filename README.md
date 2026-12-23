# AgentEvalLab

**A small, practical harness for evaluating AI agents: golden datasets, field level metrics, confidence calibration, LLM as judge, and a human review loop that improves the golden set over time.**

![tests](https://github.com/divyeshsonawane18-commits/AgentEvalLab/actions/workflows/tests.yml/badge.svg)

Shipping an agent is easy. Knowing whether version 0.2 is better than 0.1, which fields it gets wrong, and whether its confidence scores can be trusted is the hard part. AgentEvalLab answers those questions for agents that extract structured data, using [BriefAgent](https://github.com/divyeshsonawane18-commits/BriefAgent) as the worked example.

## What it measures

| Question | Metric |
| --- | --- |
| Is the agent right? | Precision, recall and F1 per field and overall |
| Does it make things up? | Hallucination rate: values returned where the golden answer is "not in the thread" |
| Does it pick the right workflow? | Task routing accuracy (here: email, eDetail or website) |
| Can we trust its confidence? | Calibration: accuracy in the high (80%+), medium (50 to 79%) and low (under 50%) bands |
| What should a human check? | Review queue: errors, misses, inventions, and correct answers given with low confidence |
| Did the new version regress? | Run comparison with per field regression list |

## The loop

```mermaid
flowchart LR
    G[(Golden set)] --> R[Run agent]
    R --> S[Score fields<br/>exact or LLM judge]
    S --> M[Report: F1, hallucination,<br/>calibration]
    S --> Q[Review queue]
    Q --> H[Human reviewer]
    H -->|agent was right| G
    H -->|agent was wrong| F[Fix the agent]
    F --> R
```

## A real run: catching bugs before users do

Version 0.1 of BriefAgent scored **95.8% F1** on the 8 case golden set. The review queue showed three problems:

| Case | Field | Expected | Got | Cause |
| --- | --- | --- | --- | --- |
| email_003 | release_date | 2027-03-03 | missed | Dates like "March 3rd, 2027" were not parsed |
| email_003 | send_date | 2027-03-03 | missed | Same bug |
| edetail_002 | slide_count | 14 | 10 (confidence 0.80) | First mention won; the thread later said "make it 14 slides" |

After fixing both bugs and adding regression tests in BriefAgent, version 0.2 scored **98.6% F1** with no regressed fields:

```text
| Metric             | Base  | New   | Change |
| precision          | 97.2% | 98.6% | +1.4%  |
| recall             | 94.5% | 98.6% | +4.1%  |
| f1                 | 95.8% | 98.6% | +2.8%  |
| hallucination_rate | 0.0%  | 0.0%  | +0.0%  |
```

One error remains on purpose: when a thread says "Germany" but mentions adapting for "Spain later", the agent picks Spain with 0.55 confidence. That lands in the medium band, so BriefAgent asks the user to confirm instead of guessing. The calibration table shows the bands working in version 0.2: 100% accuracy across 70 high band predictions and 67% across 3 medium band ones, which is exactly where a human check belongs.

Both runs are saved in [`examples/`](examples/).

## Quick start

```bash
git clone https://github.com/divyeshsonawane18-commits/AgentEvalLab.git
cd AgentEvalLab
pip install -e ".[briefagent]"

# evaluate the agent and save the run
agenteval run datasets/briefing_golden_v1.jsonl --out reports/run1

# score saved predictions without running the agent
agenteval run datasets/briefing_golden_v1.jsonl --predictions examples/briefagent_v0.2/predictions.jsonl

# compare two versions
agenteval compare examples/briefagent_v0.1 examples/briefagent_v0.2

# human review of the queue, then fold corrections into a new golden set
agenteval review reports/run1 --reviewer your_name
agenteval apply-labels datasets/briefing_golden_v1.jsonl reports/run1/labels.jsonl --out datasets/briefing_golden_v2.jsonl
```

LLM as judge for free text fields such as key messages (exact match stays in place for dates, numbers and choices):

```bash
pip install -e ".[llm]"
export ANTHROPIC_API_KEY=your_key
agenteval run datasets/briefing_golden_v1.jsonl --judge
```

## Evaluating your own agent

```python
from agentevallab import Case, FieldPrediction, Prediction, evaluate, to_markdown
from agentevallab.adapters import FunctionAdapter

def my_agent(case: Case) -> Prediction:
    return Prediction(case.id, {"brand": FieldPrediction("Paincure", 0.9)}, task="email")

report, _ = evaluate(FunctionAdapter(my_agent, "my_agent"), cases)
print(to_markdown(report))
```

## Golden set design

The [golden set](datasets/briefing_golden_v1.jsonl) is small but deliberate. Each case is tagged with the behaviour it tests: `multi_message`, `override`, `ambiguous_country`, `date_format`, `asset_routing`, `mlr_to_follow` and `sparse` (a vague request where most fields should stay empty, to catch hallucination). All brands and people are fictional.

## Human data quality

Reviewer labels are stored as JSONL with reviewer and timestamp, so every change to the golden set can be audited. `agreement()` reports how often two reviewers labelled the same item the same way, a quick check on label quality before the corrections are trusted.

## About

Built by [Divyesh Sonawane](https://github.com/divyeshsonawane18-commits), AI Product Manager, with Claude as a pair programmer. MIT licensed.

## Independent product release QA (v0.2)

AgentEvalLab also supports **web/app quality and release decisions** for
TrainMap India and FunLearn. It preserves the original structured AI eval
commands while adding browser profiles, explicit missing coverage, repeatable
AI behavior traces, defect fingerprints and release-specific GO/NO_GO reports.

See [release operations and example commands](qa/README.md), including safe
staging scope, how to supply review evidence, and the bug/retest workflow.
The GitHub workflow is advisory until the product's deployment pipeline
requires its release-specific result. An unavailable test never counts as a pass.

The [product management playbook](qa/product-management.md) also brings
continuous discovery, outcome measurement, evidence-based prioritization,
experiment design, delivery metrics and post-launch learning into independent
release evaluation.
