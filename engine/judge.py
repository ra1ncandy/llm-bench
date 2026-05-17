"""
Judge: nezávislý model hodnotí výstupy ostatných modelov.

KĽÚČOVÝ koncept na obhajobu:
LLM-as-judge bez pevnej rubriky = šum. Model by hodnotil "podľa nálady".
Preto:
  1. judge dostane PEVNÚ rubriku (rovnaké kritériá pre všetky výstupy)
  2. nútime ho vrátiť ŠTRUKTÚROVANÝ JSON (nie voľný text) -> merateľné
  3. judge je INÝ model než ten ktorý generoval (znižuje self-bias;
     model má tendenciu uprednostniť vlastný štýl)

Rubrika je v config/rubric.json - judge logika a kritériá sú oddelené,
takže kritériá viem zmeniť bez zásahu do kódu.
"""

import json


JUDGE_SYSTEM = (
    "Si prísny hodnotiteľ kvality textových výstupov. "
    "Hodnotíš striktne podľa zadanej rubriky. "
    "Nehodnotíš podľa vlastného vkusu, len podľa kritérií. "
    "Vraciaš VÝHRADNE platný JSON, žiadny iný text, žiadne markdown bloky."
)


def build_judge_prompt(task: dict, model_output: str, rubric: dict) -> str:
    """Poskladá prompt pre judge: úloha + výstup + rubrika + požadovaný JSON tvar."""
    criteria_desc = "\n".join(
        f'- {c["name"]} (0-5): {c["description"]}' for c in rubric["criteria"]
    )
    criteria_keys = ", ".join(f'"{c["name"]}"' for c in rubric["criteria"])

    return f"""ÚLOHA, KTORÁ BOLA ZADANÁ MODELU:
{task['prompt']}

VÝSTUP MODELU, KTORÝ HODNOTÍŠ:
\"\"\"
{model_output}
\"\"\"

RUBRIKA (každé kritérium hodnoť 0-5):
{criteria_desc}

Vráť JSON presne v tomto tvare:
{{
  "scores": {{ {criteria_keys} }},
  "weighted_total": <vážený priemer 0-5 podľa dôležitosti, zaokrúhli na 2 desatinné>,
  "verdict": "PASS" alebo "FAIL",
  "issues": ["konkrétny problém 1", "..."],
  "reasoning": "1-2 vety prečo toto skóre"
}}

PASS = weighted_total >= {rubric['pass_threshold']}. Buď prísny."""


def judge_output(
    client,
    judge_model: str,
    task: dict,
    model_output: str,
    rubric: dict,
) -> dict:
    """
    Spustí judge nad jedným výstupom. Vždy vráti dict so skóre.
    Ak judge nevráti platný JSON (stáva sa) -> graceful fallback,
    benchmark nepadne, len daný riadok dostane verdict UNPARSED.
    """
    if not model_output.strip():
        return {
            "scores": {},
            "weighted_total": 0.0,
            "verdict": "FAIL",
            "issues": ["prázdny výstup modelu"],
            "reasoning": "model nevrátil text",
        }

    prompt = build_judge_prompt(task, model_output, rubric)
    res = client.call(judge_model, prompt, system=JUDGE_SYSTEM)

    if not res["ok"]:
        return {
            "scores": {},
            "weighted_total": 0.0,
            "verdict": "JUDGE_ERROR",
            "issues": [f"judge volanie zlyhalo: {res['error']}"],
            "reasoning": "",
        }

    raw = res["text"].strip()
    # modely občas zabalia JSON do ```json ... ``` - očistíme
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[4:] if raw.lower().startswith("json") else raw

    try:
        parsed = json.loads(raw)
        # poistka: doplň chýbajúce kľúče nech downstream kód nepadne
        parsed.setdefault("scores", {})
        parsed.setdefault("weighted_total", 0.0)
        parsed.setdefault("verdict", "UNPARSED")
        parsed.setdefault("issues", [])
        parsed.setdefault("reasoning", "")
        return parsed
    except json.JSONDecodeError:
        return {
            "scores": {},
            "weighted_total": 0.0,
            "verdict": "UNPARSED",
            "issues": ["judge nevrátil platný JSON"],
            "reasoning": raw[:200],
        }
