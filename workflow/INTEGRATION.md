# n8n — prepojenie na engine a demo mód

Tento návod popisuje dve veci:
1. ako workflow zavolá Python selektor (prepojenie)
2. ako zariadiť, aby demo vetva zbehla bez cudzích credentials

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
return [{ json: { chosen_model: out.model, reason: out.reason } }];
```

**V uzle „OpenAI Chat Model" / generačnom uzle** nahraď napevno
zadaný model výrazom:

```
{{ $node["Parse Model Choice"].json.chosen_model }}
```

Tým je diera „prečo tento model" vyriešená — model vyberá tvoj
benchmark, vieš to vysvetliť, a sedí to s CV.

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

**OpenAI Chat Model:**
- po prepojení (časť 1) model vyberá selektor; pre čisté demo bez
  API kľúča nahraď generačný uzol Code uzlom, ktorý vráti krátky
  mock článok (rovnaký princíp ako `--demo` v engine)

**Update Content Dashboard (Google Sheets):**
- v demo vetve nahraď zápisom do `NoOp` / Code uzla, ktorý len
  vráti finálny objekt (žiadny zápis do cudzieho Sheets)

**Optional Notify Editor / Real SERP API** — nechaj deaktivované,
sú označené ako optional, to je v poriadku.

Výsledok: `Manual Demo Trigger → mock úlohy → selektor → mock
generovanie → kontrola kvality → routing` zbehne celé bez jediného
externého účtu. Reálne uzly (Sheets, model API) ostávajú vo
workflowe ako produkčná vetva a sú zdokumentované v README.

## 3. Export do repa

V n8n: otvor workflow → menu (⋯) → **Download** → ulož ako
`workflow/workflow.json`.

**Pred commitom over, že v JSON nie sú žiadne API kľúče ani
credentials** (n8n ich štandardne neexportuje — aj tak to prejdi
očami, je to ten istý secrets reflex ako pri tokene).

Pridaj aj screenshot celého workflowu ako `workflow/overview.png`.
