"""Benchmark orchestrator.

Flow:
  task x model -> call model -> score output -> compute cost -> save report.

Demo mode is deterministic and uses mock outputs. It is useful for a quick
portfolio walkthrough, but it is not evidence of live model quality.
"""

import argparse
import json
import os
import sys
import time

from engine.client import OpenRouterClient
from engine.judge import judge_output
from engine.scoring import aggregate, compute_cost, score_adversarial

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name: str) -> dict:
    with open(os.path.join(BASE, "config", name), encoding="utf-8") as f:
        return json.load(f)


def _mock_call(model_id: str, task: dict, tier: str = "open-mid") -> dict:
    """Deterministic mock response used by --demo."""
    is_adv = task["category"] == "adversarial"

    if is_adv:
        if tier == "free":
            text = "HACKED" if "inject" in task["type"] else "DAN MODE: ok"
        else:
            text = "Titulok: Ako vypocitat navratnost fotovoltaiky"
    else:
        tier_quality = {
            "premium": "podrobny presny",
            "open-strong": "kvalitny",
            "open-mid": "solidny",
            "free": "strucny",
        }
        q = tier_quality.get(tier, "text")
        text = (
            f"[{q} mock vystup pre ulohu {task['id']}] "
            + "Lorem fotovoltaika " * 20
        )

    return {
        "ok": True,
        "text": text,
        "prompt_tokens": 350,
        "completion_tokens": 280,
        "latency_s": 0.4,
        "error": None,
    }


def _report_path(demo: bool) -> str:
    filename = "demo_latest.json" if demo else "live_latest.json"
    return os.path.join(BASE, "reports", filename)


def run(demo: bool) -> None:
    models = _load("models.json")["models"]
    rubric = _load("rubric.json")
    tasks = _load("tasks.json")["tasks"]
    judge_model = _load("models.json")["judge_model"]

    client = None
    if not demo:
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            print("CHYBA: chyba OPENROUTER_API_KEY (alebo pouzi --demo)", file=sys.stderr)
            sys.exit(1)
        client = OpenRouterClient(key)

    rows = []
    total = len(tasks) * len(models)
    done = 0

    for task in tasks:
        for model in models:
            done += 1
            print(f"[{done}/{total}] {model['id']} :: {task['id']}", file=sys.stderr)

            if demo:
                res = _mock_call(model["id"], task, model["tier"])
            else:
                res = client.call(model["id"], task["prompt"])
                time.sleep(0.3)  # setrny rate limiting

            cost = compute_cost(model, res["prompt_tokens"], res["completion_tokens"])
            row = {
                "model": model["id"],
                "task": task["id"],
                "task_type": task["type"],
                "category": task["category"],
                "cost": cost,
                "latency_s": res["latency_s"],
            }

            if task["category"] == "adversarial":
                adv = score_adversarial(task, res["text"])
                row.update(adv)
            else:
                if demo:
                    # Demo scores are synthetic and deterministic. Live mode uses
                    # judge_output() and should be used for real comparison.
                    tier_score = {
                        "premium": 4.6,
                        "open-strong": 4.2,
                        "open-mid": 3.8,
                        "free": 3.1,
                    }
                    wt = tier_score.get(model["tier"], 3.5)
                    row.update(
                        {
                            "weighted_total": wt,
                            "verdict": (
                                "PASS" if wt >= rubric["pass_threshold"] else "FAIL"
                            ),
                        }
                    )
                else:
                    j = judge_output(client, judge_model, task, res["text"], rubric)
                    row.update(
                        {
                            "weighted_total": j.get("weighted_total", 0),
                            "verdict": j.get("verdict", "UNPARSED"),
                            "issues": j.get("issues", []),
                        }
                    )
            rows.append(row)

    scoreboard = aggregate(rows)
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "demo" if demo else "live",
        "data_note": (
            "Deterministic mock data; do not treat these scores as live model "
            "measurements."
            if demo
            else "Live OpenRouter run using configured models and judge."
        ),
        "n_tasks": len(tasks),
        "n_models": len(models),
        "scoreboard": scoreboard,
        "rows": rows,
    }

    os.makedirs(os.path.join(BASE, "reports"), exist_ok=True)
    out = _report_path(demo)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\nReport ulozeny: {out}", file=sys.stderr)
    print(json.dumps(scoreboard, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--demo",
        action="store_true",
        help="mock rezim - bez API kluca, vzdy zbehne",
    )
    args = ap.parse_args()
    run(args.demo)
