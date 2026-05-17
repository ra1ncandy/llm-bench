# n8n — prepojenie na engine a demo mód

Tento návod popisuje dve veci:
1. ako workflow zavolá Python selektor (prepojenie)
2. ako zariadiť, aby demo vetva zbehla bez cudzích credentials

V repozitári je aj importovateľný demo workflow:

```text
workflow/workflow.json
```

Je to verejná demo vetva bez credentials. Reálne Google Sheets, SERP API
a model API uzly treba v produkčnom workflowe doplniť vlastnými účtami.

## 1. Prepojenie: workflow volá selektor

Cieľ: model na generovanie sa nevyberá napevno, ale podľa benchmarku.

**Pridaj do workflowu pred uzol „Generate SEO/GEO…" jeden uzol typu
Execute Command:**

- Name: `Select Model (engine)`
- Command:
  ```
  python -m engine.selector {{ $json.task_type || "article" }}
  ```
- Working directory: cesta k repu `llm-bench`
- (selektor vypíše JSON na stdout)

**Za ním Code/Set uzol `Parse Model Choice`** — prečíta stdout a
vytiahne `model`:

```javascript
const out = JSON.parse($json.stdout);
return [{
  json: {
    chosen_model: out.model,
    reason: out.reason,
    report_mode: out.report_mode,
    report_file: out.report_file
  }
}];
```

**V uzle „OpenAI Chat Model" / generačnom uzle** nahraď napevno
zadaný model výrazom:

```
{{ $node["Parse Model Choice"].json.chosen_model }}
```

Selector preferuje `reports/live_latest.json`. Ak existuje iba demo report,
vráti aj `report_mode: "demo"`, aby bolo jasné, že ide o mock dáta.

## 2. Demo mód — nech zbehne bez credentials

Tri uzly mali červený trojuholník (chýbajúce credentials). Aby si
recruiter projekt naimportoval a spustil bez svojich účtov:

**Read New Content Tasks (Google Sheets):**
- pridaj pred neho `Manual Demo Trigger` vetvu
- nahraď čítanie zo Sheets uzlom Code, ktorý vráti 1–2 mock úlohy:
  ```javascript
  return [{ json: { task_type: "article",
    keyword: "navratnost fotovoltaiky",
    title: "Ako vypocitat navratnost fotovoltaiky" } }];
  ```

**Model generation node:**
- po prepojení (časť 1) model vyberá selektor; pre čisté demo bez
  API kľúča nahraď generačný uzol Code uzlom, ktorý vráti krátky
  mock článok (rovnaký princíp ako `--demo` v engine)

**Update Content Dashboard (Google Sheets):**
- v demo vetve nahraď zápisom do `NoOp` / Code uzla, ktorý len
  vráti finálny objekt (žiadny zápis do cudzieho Sheets)

**Optional Notify Editor / Real SERP API** — nechaj deaktivované,
sú označené ako optional, to je v poriadku.

Výsledok: `Manual Demo Trigger → mock úlohy → selektor → mock
generovanie → kontrola kvality → NoOp final object` zbehne bez jediného
externého účtu. Workflow nepublikuje obsah automaticky; finálny výstup je
určený na ľudskú kontrolu alebo dashboard update.

## 3. Export do repa

V n8n: otvor workflow → menu (⋯) → **Download** → ulož ako
`workflow/workflow.json`.

**Pred commitom over, že v JSON nie sú žiadne API kľúče ani
credentials** (n8n ich štandardne neexportuje — aj tak to prejdi
očami, je to ten istý secrets reflex ako pri tokene).

Pridaj aj screenshot celého workflowu ako `workflow/overview.png`.
