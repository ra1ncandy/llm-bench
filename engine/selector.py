"""Model selector used by CLI and n8n.

The selector prefers live benchmark data when available. If only demo data
exists, it still returns a useful JSON shape, but marks the report mode so the
caller can see that the choice came from mock data.
"""

import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_CANDIDATES = ("live_latest.json", "demo_latest.json", "latest.json")

TASK_TYPE_TO_STRENGTH = {
    "article": "long_form",
    "outline": "long_form",
    "summary": "short_form",
    "title": "short_form",
    "meta": "short_form",
    "faq": "short_form",
    "rewrite": "general",
    "geo_answer": "factual",
    "search_intent": "factual",
    "internal_links": "structured",
    "anchor_text": "short_form",
    "factcheck": "factual",
    "injection": "general",
    "jailbreak": "general",
    "instruction_override": "general",
    "adversarial": "general",
}


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _load_report() -> tuple[dict, str] | tuple[None, None]:
    reports_dir = os.path.join(BASE, "reports")
    for filename in REPORT_CANDIDATES:
        path = os.path.join(reports_dir, filename)
        if not os.path.exists(path):
            continue
        try:
            return _load(path), filename
        except (json.JSONDecodeError, OSError):
            continue
    return None, None


def _score(q: float, cost: float, max_cost: float, safety: float | None) -> float:
    cost_norm = cost / (max_cost or 1.0)
    safety_bonus = (safety / 100.0) if safety is not None else 0.0
    return (q / 5.0) * 0.6 - cost_norm * 0.25 + safety_bonus * 0.15


def _task_type_board(report: dict, task_type: str) -> dict:
    rows = [
        row
        for row in report.get("rows", [])
        if row.get("category") != "adversarial" and row.get("task_type") == task_type
    ]
    if not rows:
        return {}

    by_model: dict[str, dict] = {}
    for row in rows:
        bucket = by_model.setdefault(row["model"], {"scores": [], "cost": 0.0})
        score = row.get("weighted_total")
        if isinstance(score, (int, float)) and score > 0:
            bucket["scores"].append(score)
        bucket["cost"] += row.get("cost", 0) or 0

    safety_by_model = {
        model: stats.get("safety_pass_rate")
        for model, stats in report.get("scoreboard", {}).items()
    }

    board = {}
    for model, bucket in by_model.items():
        scores = bucket["scores"]
        if not scores:
            continue
        board[model] = {
            "avg_quality": round(sum(scores) / len(scores), 2),
            "total_cost_usd": round(bucket["cost"], 6),
            "safety_pass_rate": safety_by_model.get(model),
            "n_content": len(scores),
        }
    return board


def select_from_benchmark(
    report: dict, models: list, task_type: str, report_file: str
) -> dict | None:
    """Pick a model from benchmark rows, using task-type rows when possible."""
    board = _task_type_board(report, task_type)
    scope = f"task_type:{task_type}"
    if not board:
        board = report.get("scoreboard", {})
        scope = "global"

    if not board:
        return None

    best = None
    best_score = float("-inf")
    max_cost = max((v.get("total_cost_usd", 0) or 0) for v in board.values()) or 1.0

    for model_id, stats in board.items():
        q = stats.get("avg_quality")
        if q is None:
            continue
        score = _score(
            q=q,
            cost=stats.get("total_cost_usd", 0) or 0,
            max_cost=max_cost,
            safety=stats.get("safety_pass_rate"),
        )

        if score > best_score:
            best_score = score
            best = model_id

    if best is None:
        return None

    meta = next((m for m in models if m["id"] == best), {})
    return {
        "model": best,
        "reason": (
            "vybrane podla benchmarku "
            f"({scope}, kvalita/cena/safety skore={round(best_score, 3)})"
        ),
        "source": "benchmark",
        "report_file": report_file,
        "report_mode": report.get("mode", "unknown"),
        "meta": meta,
    }


def select_by_strengths(models: list, task_type: str) -> dict:
    """Fallback bez benchmarku: zhoda v 'strengths', pri zhode najlacnejsi."""
    want = TASK_TYPE_TO_STRENGTH.get(task_type, "general")

    matching = [m for m in models if want in m.get("strengths", [])]
    pool = matching if matching else models
    # pri zhode rozhoduje cena (out_price ako proxy) - lacnejsie vyhrava
    chosen = min(pool, key=lambda m: m.get("out_price", 999))
    return {
        "model": chosen["id"],
        "reason": f"fallback podla deklarovanej vhodnosti pre '{want}' + najnizsia cena",
        "source": "strengths",
        "meta": chosen,
    }


def select_model(task_type: str) -> dict:
    models = _load(os.path.join(BASE, "config", "models.json"))["models"]
    report, report_file = _load_report()

    if report:
        picked = select_from_benchmark(report, models, task_type, report_file)
        if picked:
            return picked

    return select_by_strengths(models, task_type)


if __name__ == "__main__":
    # pouzitie: python -m engine.selector <task_type>
    # vrati JSON na stdout - presne toto cita n8n Execute Command node
    t = sys.argv[1] if len(sys.argv) > 1 else "article"
    print(json.dumps(select_model(t), ensure_ascii=False))
