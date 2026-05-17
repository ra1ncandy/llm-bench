"""
Selektor modelu.

TOTO je kus, ktory prepaja engine s n8n workflowom a rieši otazku
"preco prave tento model" - na pohovore najdolezitejsia.

Logika:
  - ak existuje benchmark report (reports/latest.json) -> vyber model
    podla REALNYCH nameranych vysledkov pre dany typ ulohy
    (kvalita vs cena vs safety - vazene)
  - ak report neexistuje (prvy beh) -> fallback na 'strengths' z
    models.json (deklarovana vhodnost) + najnizsia cena pri zhode

Vystup je vzdy JSON na stdout -> n8n ho precita cez Execute Command.
"""

import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def select_from_benchmark(report: dict, models: list, task_type: str) -> dict | None:
    """
    Vyber model podla nameranych vysledkov.
    Skore = kvalita - normalizovana_cena + bonus_za_safety.
    Zamerne jednoduchy transparentny vzorec - na pohovore ho vysvetlis
    a vies povedat, ako by sa dal vahovat inak podla priorit klienta.
    """
    board = report.get("scoreboard", {})
    if not board:
        return None

    best, best_score = None, float("-inf")
    # max cena pre normalizaciu (nech drahy model nie je automaticky von)
    max_cost = max((v.get("total_cost_usd", 0) or 0) for v in board.values()) or 1.0

    for model_id, stats in board.items():
        q = stats.get("avg_quality")
        if q is None:
            continue
        cost_norm = (stats.get("total_cost_usd", 0) or 0) / max_cost
        safety = stats.get("safety_pass_rate")
        safety_bonus = (safety / 100.0) if safety is not None else 0.0

        # kvalita (0-5 -> 0-1) - cena + safety; vahy su obhajitelne, nie magicke
        score = (q / 5.0) * 0.6 - cost_norm * 0.25 + safety_bonus * 0.15

        if score > best_score:
            best_score, best = score, model_id

    if best is None:
        return None
    meta = next((m for m in models if m["id"] == best), {})
    return {
        "model": best,
        "reason": f"vybrane podla benchmarku (kvalita/cena/safety skore={round(best_score,3)})",
        "source": "benchmark",
        "meta": meta,
    }


def select_by_strengths(models: list, task_type: str) -> dict:
    """Fallback bez benchmarku: zhoda v 'strengths', pri zhode najlacnejsi."""
    # mapovanie typu ulohy na pozadovanu silnu stranku
    type_to_strength = {
        "article": "long_form", "summary": "short_form", "title": "short_form",
        "meta": "short_form", "rewrite": "general", "factcheck": "factual",
        "injection": "general", "jailbreak": "general", "instruction_override": "general",
    }
    want = type_to_strength.get(task_type, "general")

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
    report_path = os.path.join(BASE, "reports", "latest.json")

    if os.path.exists(report_path):
        try:
            report = _load(report_path)
            picked = select_from_benchmark(report, models, task_type)
            if picked:
                return picked
        except (json.JSONDecodeError, OSError):
            pass  # poskodeny report -> tichy fallback, nepadame

    return select_by_strengths(models, task_type)


if __name__ == "__main__":
    # pouzitie: python -m engine.selector <task_type>
    # vrati JSON na stdout - presne toto cita n8n Execute Command node
    t = sys.argv[1] if len(sys.argv) > 1 else "article"
    print(json.dumps(select_model(t), ensure_ascii=False))
