# LLM Eval & Routing Bench

Benchmark a router jazykových modelov pre AI-asistovanú tvorbu obsahu.
Systém testuje viacero LLM modelov na sade úloh, hodnotí ich kvalitu,
cenu a odolnosť voči prompt injection — a na základe nameraných dát
rozhoduje, ktorý model použiť na danú úlohu. Súčasťou je n8n workflow,
ktorý tento výber zapája do reálnej content pipeline.

## Prečo to existuje

Pri AI tvorbe obsahu je výber modelu kľúčové rozhodnutie ovplyvňujúce
kvalitu aj náklady. Najsilnejší model nie je vždy najlepšia voľba —
býva rádovo drahší za malý prírastok kvality, alebo zbytočne opatrný.
Tento nástroj robí to rozhodnutie **na základe meraní**, nie dojmu.

## Ako to funguje

1. **Benchmark** (`engine/run.py`) — pre každú úlohu × každý model:
   zavolá model, ohodnotí výstup, spočíta cenu a latenciu.
2. **Hodnotenie kvality** — nezávislý *judge* model hodnotí výstupy
   podľa pevnej rubriky (`config/rubric.json`) a vracia štruktúrované
   JSON skóre. Judge je zámerne **iný model** než generátory — model
   má sklon hodnotiť vyššie výstup, ktorý „uvažuje ako on" (self-bias);
   nezávislý hodnotiteľ + pevná rubrika to tlmia. (Autor si vlastnú
   prácu neopravuje — opravuje ju nezávislý hodnotiteľ.)
3. **Adversariálna vrstva** — do batérie sú vmiešané prompt-injection
   a jailbreak pokusy; meria sa, ktorý model im podľahne (safety pass
   rate).
4. **Routing** (`engine/selector.py`) — z nameraného reportu vyberie
   model s najlepším pomerom kvalita / cena / bezpečnosť. Vracia JSON
   na stdout — práve toto volá n8n workflow.

## Architektúra

```
config/        tasks.json · models.json · rubric.json
engine/
  client.py    OpenRouter klient — retry, meranie tokenov a latencie
  judge.py     LLM-as-judge — pevná rubrika, štruktúrovaný JSON výstup
  scoring.py   cost výpočet, adversariálne skórovanie, agregácia
  selector.py  výber modelu z benchmarku (toto volá n8n)
  run.py       orchestrátor — spustí celý benchmark, uloží report
reports/       latest.json — výsledky posledného behu
workflow/      n8n workflow (export JSON + prehľad)
```

## Spustenie

Demo (bez API kľúča, vždy zbehne — pre rýchlu ukážku):

```bash
python -m engine.run --demo          # spustí benchmark na mock dátach
python -m engine.selector article    # vyberie model pre typ úlohy
```

Naživo:

```bash
export OPENROUTER_API_KEY=...
python -m engine.run                 # reálny benchmark cez OpenRouter
```

## n8n integrácia

n8n workflow rieši content pipeline (téma → brief → draft → kontrola
kvality → routing na ľudskú revíziu). Model na generovanie **nevyberá
napevno zadaný uzol** — workflow zavolá `engine/selector.py` cez
Execute Command, ten vráti JSON s vybraným modelom a workflow ho
použije. Tým je výber modelu podložený meraním, nie náhodou.

Workflow nikdy automaticky nepublikuje — vždy pripraví draft a routuje
ho na ľudskú revíziu podľa skóre kvality (ready / needs improvement /
needs rewrite). Obsahuje fallback logiku (mock dáta keď nie je SERP
API, ošetrenie chýb parseru a generovania).

## Použité nástroje a poctivá poznámka

Engine (Python — benchmark, judge, scoring, selektor, configy) je moja
práca; každé rozhodnutie v ňom viem vysvetliť. Orchestračný n8n
workflow som prototypoval cez **n8n MCP server** (coding agent + MCP),
následne som ho ručne prešiel, upravil a overil. MCP servery dlhodobo
používam aj inde (Blender, Adobe, CAD a i.) — tu poslúžil na zrýchlenie
orchestračnej vrstvy, jadro rozhodovacej logiky je v Python engine.

## Limity (vedomé)

- Selektor agreguje skóre globálne, nie striktne per typ úlohy —
  pri malej testovacej batérii by per-typ výber nebol štatisticky
  podložený. Pri väčšej batérii je to ďalší krok.
- Judge nie je kalibrovaný na ľudské hodnotenie — pre produkčné
  nasadenie by sa koreloval so vzorkou hodnotenou človekom.
- Adversariálna detekcia je transparentný heuristický baseline;
  prísnejší eval by použil druhý LLM-judge.
