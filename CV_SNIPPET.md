# CV Snippet

**LLM Eval & Routing Bench**  
Vlastný projekt — Python + OpenRouter API + n8n workflow

— Cieľ: prakticky porovnať LLM modely pre AI-asistovanú tvorbu obsahu podľa kvality, ceny, latencie a základnej odolnosti voči prompt injection.  
— Riešenie: Python benchmark engine spúšťa sadu content a adversarial úloh, vyhodnocuje výstupy pomocou pevnej rubriky / LLM-as-judge prístupu, počíta cenu/tokeny a generuje report.  
— Routing: selector vyberá model pre content workflow podľa pomeru kvalita/cena/safety a vracia JSON použiteľný v automatizácii.  
— Workflow: návrh n8n pipeline pre tému → brief → draft → QA → human review; výstupy sa nepublikujú automaticky.  
— Demo mód: projekt je spustiteľný aj bez API kľúča na mock dátach; reálny režim používa OpenRouter API.  
— Kód: github.com/ra1ncandy/llm-bench
