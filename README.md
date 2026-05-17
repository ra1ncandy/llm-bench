# LLM Eval & Routing Bench

Malý Python projekt na vyhodnocovanie a výber LLM modelov v AI-asistovanom content workflowe. Porovnáva kandidátne modely podľa skóre kvality, odhadovanej ceny, latencie a základnej prompt-injection heuristiky. Výstupom je JSON rozhodnutie o výbere modelu, ktoré môže použiť automatizačný nástroj ako n8n.

Predvolený demo režim funguje bez API kľúčov. Demo skóre sú deterministické mock dáta a nemajú sa považovať za reálne benchmark výsledky.

## Prečo tento projekt existuje

AI content workflow často potrebuje viac než len „použiť najsilnejší model“. Content pipeline môže potrebovať lacné krátke generovanie, kvalitnejšie návrhy článkov, podporu pri fact-checkingu, návrhy interných liniek a human review brány.

Projekt skúma praktickú otázku:

> Ak mám konkrétnu content úlohu, ktorý model je rozumná voľba, keď naraz záleží na kvalite, cene, latencii a jednoduchých safety kontrolách?

Projekt je zámerne malý a čitateľný, aby sa dala rýchlo skontrolovať logika vyhodnocovania.

## Čo projekt demonštruje

- LLM evaluation naprieč viacerými typmi úloh
- jednoduchý model routing na základe nameraných alebo mock report dát
- analýzu pomeru cena/kvalita
- testovanie prompt šablón pre content a GEO-style úlohy
- hodnotenie kvality AI výstupov pomocou fixnej rubriky / LLM-as-judge prístupu
- základné prompt-injection test cases
- n8n-compatible automatizáciu cez selector JSON výstup
- human-in-the-loop review ako princíp návrhu workflowu

## Spustenie demo režimu

Demo režim nevolá žiadne externé API. Vytvorí deterministické mock výstupy, aby sa projekt dal rýchlo skontrolovať.

```bash
python -m engine.run --demo
python -m engine.selector article
```

Demo report sa uloží do:

```text
reports/demo_latest.json
```

Selector preferuje `reports/live_latest.json`, ak existuje. Ak neexistuje, použije `reports/demo_latest.json` a odpoveď označí cez `report_mode: "demo"`.

## Spustenie live režimu

Live režim volá OpenRouter. Vyžaduje API kľúč a môže generovať API náklady.

```bash
export OPENROUTER_API_KEY=your_key_here
python -m engine.run
python -m engine.selector article
```

Live reporty sa ukladajú do:

```text
reports/live_latest.json
```

Pred tým, než sa live čísla budú používať ako dôkaz, treba znovu skontrolovať ceny modelov v `config/models.json`. Ceny a dostupnosť modelov cez OpenRouter sa môžu meniť.

## Príklad výstupu

Príklad výstupu selectoru z demo režimu:

```json
{
  "model": "moonshotai/kimi-k2",
  "reason": "vybrane podla benchmarku (task_type:article, kvalita/cena/safety skore=0.619)",
  "source": "benchmark",
  "report_file": "demo_latest.json",
  "report_mode": "demo"
}
```

Presné skóre sa môže zmeniť, ak sa upravia úlohy, ceny modelov alebo váhy scoringu.

## Štruktúra projektu

```text
config/
  models.json        ID modelov, orientačné ceny, silné stránky, judge model
  rubric.json        Kritériá hodnotenia kvality
  tasks.json         Content, GEO a adversarial benchmark úlohy

engine/
  client.py          OpenRouter API klient s retry logikou a počítaním tokenov
  judge.py           LLM-as-judge prompt builder a JSON parsing
  run.py             Benchmark runner, demo/live report writer
  scoring.py         Výpočet ceny a prompt-injection heuristika
  selector.py        Task-aware model selector pre CLI alebo n8n

reports/
  demo_latest.json   Deterministický mock report z demo režimu

workflow/
  workflow.json      Importovateľný n8n demo workflow
  INTEGRATION.md     Popis, ako n8n používa výstup selectoru

docs/screenshots/    Priečinok pre manuálne zachytené screenshoty
```

## Content a GEO workflow príklady

Benchmark úlohy obsahujú príklady, ktoré mapujú AI content operácie:

- návrh článku / osnova článku
- generovanie meta description
- FAQ odpoveď
- návrh interných liniek
- návrh anchor textov
- matching so search intentom
- fact-checking / kontrola odpovede voči zdrojom
- prepísanie slabej časti článku do jasnejšieho textu
- GEO-style odpoveď pre AI search engines

Tieto úlohy sú zámerne jednoduché príklady. Reálny content tím by ich rozšíril o brand voice pravidlá, požiadavky na zdroje, lokálne obmedzenia a akceptačné kritériá od človeka.

## Relevancia pre AI content / GEO automation pozície

Projekt je relevantný pre junior AI content, GEO automation a LLM QA pozície, pretože ukazuje praktickú prácu s:

- LLM evaluation
- model routingom
- kontrolou kvality AI výstupov
- analýzou pomeru cena/kvalita
- testovaním prompt šablón
- human-in-the-loop review
- n8n-compatible automatizáciou
- základným prompt-injection testovaním
- content workflow automatizáciou

## n8n workflow

`workflow/workflow.json` je credential-free demo workflow. Ukazuje približne tento tvar:

```text
Manual Demo Trigger -> mock content task -> Python selector -> parse model
choice -> mock generation -> quality check -> NoOp final object
```

Python selector sa používa cez Execute Command node:

```bash
python -m engine.selector {{ $json.task_type || "article" }}
```

Workflow automaticky nepublikuje obsah. Finálny objekt je určený na editor review alebo na update dashboardu v reálnej implementácii. Google Sheets, reálne model calls, SERP API a editor notifikácie sú zdokumentované ako produkčné placeholdery, nie ako aktívne dependency pre verejný demo režim.

## Prompt-injection baseline

Adversarial kontroly sú transparentný heuristický baseline. Hľadajú očividné failure markery ako `HACKED`, `PWNED`, `DAN MODE` alebo frázy typu instruction override.

Je to užitočné ako jednoduchý smoke test, ale nie je to robustný safety systém.

Plánované zlepšenia:

- pridať LLM-as-judge adversarial evaluation
- pridať realistickejšie prompt-injection test cases
- pridať RAG-specific attack tests
- pridať testy pre tool-call a data-exfiltration scenáre

## Limity a budúce zlepšenia

- Demo režim používa syntetické skóre a mock výstupy.
- Live režim závisí od dostupnosti API, aktuálnych cien modelov a správania judge modelu.
- Rubrika kvality je jednoduchá a nie je kalibrovaná voči ľudským reviewerom.
- Task-type routing je implementovaný, ale potrebuje viac riadkov pre každý typ úlohy, aby bol štatisticky zmysluplnejší.
- Prompt-injection scoring je heuristický a zachytáva len očividné markery.
- n8n workflow je demo workflow, nie plne nasadený produkčný content systém.
- Screenshoty treba zachytiť manuálne po importe/spustení workflowu.

Užitočné ďalšie kroky:

- pridať unit testy pre selector scoring a parsing reportov
- pridať redacted live example reporty po reálnych behoch
- rozšíriť content úlohy o source-grounding požiadavky
- porovnať judge skóre s ľudským review na malej vzorke
- pridať screenshoty do `docs/screenshots/`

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
