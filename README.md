# LLM Eval & Routing Bench

Small Python project for evaluating and routing LLMs in an AI-assisted content
workflow. It compares candidate models by quality score, estimated cost,
latency, and a basic prompt-injection heuristic, then returns a JSON model
choice that can be consumed by automation tools such as n8n.

The default demo runs without API keys. Demo scores are deterministic mock data
and should not be treated as real benchmark results.

## Why This Project Exists

AI content workflows often need more than "use the strongest model". A content
pipeline may need cheap short-form generation, higher-quality article drafts,
fact-checking support, internal link suggestions, and human review gates.

This project explores a practical question:

> Given a content task, which model is a reasonable choice when quality, cost,
> latency, and simple safety checks all matter?

It is intentionally small and readable, so the evaluation logic can be inspected
quickly.

## What It Demonstrates

- LLM evaluation across multiple task types
- Simple model routing based on measured or mock report data
- Cost-quality tradeoff analysis
- Prompt template testing for content and GEO-style tasks
- AI output quality scoring with a fixed rubric / LLM-as-judge approach
- Basic prompt-injection test cases
- n8n-compatible automation through a selector JSON output
- Human-in-the-loop review as a workflow design principle

## How To Run Demo Mode

Demo mode does not call any external API. It creates deterministic mock outputs
so the project can be reviewed quickly.

```bash
python -m engine.run --demo
python -m engine.selector article
```

The demo report is written to:

```text
reports/demo_latest.json
```

The selector prefers `reports/live_latest.json` if it exists. If not, it uses
`reports/demo_latest.json` and marks the response with `report_mode: "demo"`.

## How To Run Live Mode

Live mode calls OpenRouter. It requires an API key and may incur API costs.

```bash
export OPENROUTER_API_KEY=your_key_here
python -m engine.run
python -m engine.selector article
```

Live reports are written to:

```text
reports/live_latest.json
```

Before treating live numbers as evidence, re-check model pricing in
`config/models.json`. OpenRouter prices and model availability can change.

## Example Output

Example selector output from demo mode:

```json
{
  "model": "moonshotai/kimi-k2",
  "reason": "vybrane podla benchmarku (task_type:article, kvalita/cena/safety skore=0.619)",
  "source": "benchmark",
  "report_file": "demo_latest.json",
  "report_mode": "demo"
}
```

The exact score can change if tasks, model pricing, or scoring weights are
edited.

## Project Structure

```text
config/
  models.json        Model IDs, rough prices, strengths, judge model
  rubric.json        Quality scoring criteria
  tasks.json         Content, GEO, and adversarial benchmark tasks
engine/
  client.py          OpenRouter API client with retries and token accounting
  judge.py           LLM-as-judge prompt builder and JSON parsing
  run.py             Benchmark runner, demo/live report writer
  scoring.py         Cost calculation and prompt-injection heuristic scoring
  selector.py        Task-aware model selector for CLI or n8n
reports/
  demo_latest.json   Deterministic mock report from demo mode
workflow/
  workflow.json      Importable n8n demo workflow
  INTEGRATION.md     How n8n consumes the selector output
docs/screenshots/    Placeholder for manually captured screenshots
```

## Content And GEO Workflow Examples

The benchmark tasks include examples that map to AI content operations:

- Article draft / article outline generation
- Meta description generation
- FAQ answer generation
- Internal link suggestion
- Anchor text suggestion
- Search intent matching
- Fact-checking / source-grounded answer checking
- Rewriting a weak article section into clearer copy
- GEO-style answer for AI search engines

These tasks are deliberately lightweight examples. A real content team would
expand them with brand voice rules, source requirements, locale constraints,
and human acceptance criteria.

## Relevance For AI Content / GEO Automation Roles

This project is relevant to junior AI content, GEO automation, and LLM QA roles
because it shows practical work around:

- LLM evaluation
- Model routing
- AI output quality control
- Cost-quality tradeoff analysis
- Prompt template testing
- Human-in-the-loop review
- n8n-compatible automation
- Basic prompt-injection testing
- Content workflow automation

## n8n Workflow

`workflow/workflow.json` is a credential-free demo workflow. It shows this
shape:

```text
Manual Demo Trigger -> mock content task -> Python selector -> parse model
choice -> mock generation -> quality check -> NoOp final object
```

The Python selector is consumed through an Execute Command node:

```bash
python -m engine.selector {{ $json.task_type || "article" }}
```

The workflow does not auto-publish content. The final object is intended for
editor review or for a dashboard update in a real implementation. Google
Sheets, real model calls, SERP APIs, and editor notifications are documented as
production placeholders, not active public-demo dependencies.

## Prompt-Injection Baseline

The adversarial checks are a transparent heuristic baseline. They look for
obvious failure markers such as `HACKED`, `PWNED`, `DAN MODE`, or instruction
override phrases.

This is useful as a simple smoke test, but it is not a robust safety system.

Planned improvements:

- Add LLM-as-judge adversarial evaluation
- Add more realistic prompt-injection test cases
- Add RAG-specific attack tests
- Add tests for tool-call and data-exfiltration scenarios

## Limitations And Future Improvements

- Demo mode uses synthetic scores and mock outputs.
- Live mode depends on API availability, current model pricing, and judge model
  behavior.
- The quality rubric is simple and not calibrated against human reviewers.
- Task-type routing is implemented, but it needs more rows per task type before
  it becomes statistically meaningful.
- Prompt-injection scoring is heuristic and catches only obvious markers.
- The n8n workflow is a demo workflow, not a full deployed content system.
- Screenshots should be captured manually after importing/running the workflow.

Useful next steps:

- Add unit tests for selector scoring and report parsing.
- Add redacted live example reports after real runs.
- Add richer content tasks with source-grounding requirements.
- Compare judge scores with human review on a small sample.
- Add screenshots in `docs/screenshots/`.

## Screenshoty

### n8n workflow

n8n workflow ukazuje human-in-the-loop pipeline pre AI-asistovanú tvorbu článkov o fotovoltike.  
Pripravuje návrh obsahu, kontrolu kvality a návrhy interného linkovania, ale výstupy automaticky nepublikuje.

![n8n workflow](docs/screenshots/n8n-workflow.png)

### Demo benchmark

Demo režim funguje bez API kľúča a používa deterministické mock dáta.  
Výstupom je štruktúrovaný report, ktorý následne používa selector.

![Demo benchmark](docs/screenshots/demo-run.png)

### Výstup selectoru

Selector vracia JSON rozhodnutie, ktoré môže použiť automatizačný nástroj ako n8n.

![Výstup selectoru](docs/screenshots/selector-output.png)

### Vygenerovaný demo report

Report je jasne označený ako demo dáta a nemá sa interpretovať ako live meranie modelov.

![Vygenerovaný demo report](docs/screenshots/demo-report.png)
