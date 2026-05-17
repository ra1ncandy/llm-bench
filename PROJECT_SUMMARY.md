# Project Summary

I built a small LLM evaluation and routing benchmark for AI-assisted content workflows.
It compares model outputs across content, GEO, and basic adversarial tasks, then returns a JSON model choice that can be used by automation tools.

Key technologies: Python, OpenRouter API, JSON configs, n8n workflow export, simple LLM-as-judge evaluation.

What I built: a benchmark runner, scoring logic, task-aware selector, mock demo mode, n8n-compatible workflow, and documentation for portfolio review.

What I learned: how to structure LLM evaluation around quality, cost, latency, safety checks, and human review instead of choosing a model by impression.

Limitations: demo mode uses synthetic data, live results depend on API/model availability, the safety check is only a heuristic baseline, and the rubric is not calibrated against human reviewers.

Future improvements: add tests, redacted live benchmark examples, stronger adversarial evaluation, RAG-specific attack cases, and manually captured screenshots.
