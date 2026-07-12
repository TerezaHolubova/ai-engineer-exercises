# DÍL 11 — TŘI PORTFOLIO PROJEKTY: OD ARCHITEKTURY PO PREZENTACI

*Cíl dílu: rozpracovat tři projekty do úrovně, ze které se dá rovnou stavět — souborová struktura, milníky s DoD, obsah README, a scénář, jak projekt prodat na pohovoru. Projekty jsou navržené tak, aby (a) pokryly celé spektrum požadavků z inzerátů, (b) recyklovaly kód a úkoly z Dílů 1–10 (nic z knihy nepřijde nazmar), (c) využily tvůj datový background jako diferenciátor. Tvůj český právní RAG zůstává soukromý — tyhle tři jsou nové a veřejné.*

## 11.0 Společná pravidla všech tří projektů

- Každý projekt = samostatné repo se **vším** z Dílu 7.6: README s Mermaid diagramem, demo GIF, `docker compose up`, CI badge, eval tabulka, design decisions.
- **Data jen veřejná/syntetická** — žádná data zaměstnavatele, žádné PII. U každého projektu níže je konkrétní doporučený dataset.
- Rozsahová disciplína: projekt má být **hluboký, ne široký**. Tři funkce s evalem, tracingem a testy > patnáct funkcí bez ničeho. Recruiter nepozná šířku za 90 sekund; hloubku (eval tabulka v README) ano.
- Pořadí stavby: P1 → P2 → P3 (každý staví na předchozím). Odhady počítají s tím, že úkoly z Dílů 1–10 máš hotové — projekty je skládají, ne vynalézají.
- **Deník rozhodnutí** (`docs/decisions.md`): každé netriviální rozhodnutí (proč pgvector, proč ne agent, proč práh 0.85) tři řádky — kontext, volba, důvod. Z tohohle dokumentu se na pohovoru odpovídá samo.

---

## 11.1 PROJEKT 1 — „DataDocs Assistant": produkční RAG nad dokumentací datového warehouse

### Pitch (2 věty do README i na pohovor)
*Self-hosted RAG asistent, který odpovídá na otázky nad dokumentací datové platformy — dbt modely, schémata, data dictionary — s citacemi, evaluací v CI a plnou observabilitou. Postaveno jako produkční služba: FastAPI, pgvector, hybrid search + reranking, Langfuse, Docker, GitHub Actions, Azure.*

### Proč právě tohle
Ukazuje současně produkční RAG (nejžádanější pattern trhu) a tvoji datovou identitu. Otázky typu „co znamená sloupec X a jak se počítá" řeší každý datový tým na světě — hodnotitel use-case okamžitě chápe a věří, že mu rozumíš líp než kandidát z frontendu.

### Data
**dbt projekt Jaffle Shop** (veřejné demo dbt Labs) + vlastní rozšíření: vygeneruj `manifest.json` a `catalog.json` (dbt docs generate), přidej ručně psané markdown „analytics handbook" stránky (10–20 kusů — konvence pojmenování, definice metrik, SLA popisy; klidně si je nech vygenerovat LLM a zrediguj). Výsledek: realistický, heterogenní korpus (strukturovaný JSON + volný text) — přesně ta kombinace, na které se pozná dobrý ingest.

### Architektura

```mermaid
flowchart LR
    subgraph OFFLINE[Indexace]
        A[dbt manifest + catalog + MD handbook] --> B[Ingest: parsing, cleaning, dedup]
        B --> C[Structure-aware chunking + breadcrumbs]
        C --> D[bge-m3 embeddings]
        D --> E[(pgvector + BM25)]
    end
    subgraph ONLINE[Dotaz]
        Q[POST /v1/chat] --> R[Query rewriting]
        R --> H[Hybrid retrieval + RRF]
        H --> K[Cross-encoder rerank]
        K --> P[Prompt s citacemi]
        P --> L[LLM Azure OpenAI]
        L --> S[SSE streaming odpověď]
    end
    E -.-> H
    L -.-> O[Langfuse traces + cost]
    G[Golden dataset 50+] --> CI[Nightly Ragas eval v GitHub Actions]
```

### Souborová struktura

```
datadocs-assistant/
├── README.md                  # pitch, diagram, demo GIF, eval tabulka, how-to-run
├── docs/decisions.md
├── pyproject.toml / uv.lock / .env.example / .dockerignore
├── docker-compose.yml         # api + pgvector + langfuse
├── Dockerfile
├── .github/workflows/{ci.yml, eval.yml, deploy.yml}
├── data/
│   ├── corpus/                # dbt artefakty + handbook MD
│   └── golden/golden_v1.jsonl
├── src/datadocs/
│   ├── core/{config.py, logging.py}
│   ├── schemas/{documents.py, api.py, eval.py}
│   ├── ingest/{dbt_loader.py, md_loader.py, chunking.py, pipeline.py}
│   ├── retrieval/{dense.py, bm25.py, hybrid.py, rerank.py}
│   ├── generation/{prompts.py, rag.py}
│   ├── clients/{llm.py, embeddings.py}
│   ├── evaluation/{golden.py, run_eval.py, report.py}
│   ├── api/{main.py, deps.py, errors.py, routes/}
│   └── cli.py                 # typer: ingest / eval / serve
└── tests/
```

### Milníky (recyklace: Díly 3, 4, 6, 7, 8, 9)

| M | Obsah | DoD |
|---|---|---|
| M1 | Ingest dbt artefaktů: `dbt_loader.py` převede modely/sloupce z manifest+catalog na dokumenty („Model orders: … Column status: …"), md_loader na handbook; chunking s breadcrumbs | ≥ 800 chunků v pgvector; vzorek 20 zkontrolován; opakovaný ingest přeskočí nezměněné |
| M2 | Retrieval: hybrid + RRF + rerank (kód z Dílu 3 úkolů) | eval tabulka dense/bm25/hybrid/+rerank na 30 anotovaných dotazech; recall@5 ≥ 0.8 |
| M3 | Generation: prompt s citacemi, „nevím" chování, streaming | 10 ručních testů OK; citace parsované a validované proti dodaným id |
| M4 | Golden 50 + Ragas; report generátor | faithfulness > 0.85; report v repu; 5 nejhorších otázek s diagnózou |
| M5 | API + Docker + CI (Díly 6–7) | compose up → funkční /docs; CI zelená; API testy bez sítě |
| M6 | Langfuse + nightly eval + Azure deploy (Díly 8–9) | veřejná URL; trace screenshot; nightly workflow s regresním prahem |

**Odhad:** 40–55 h čisté práce (s hotovými úkoly z knihy spíš spodní hranice).

### Co zvýraznit v README
Eval tabulku (M2 + M4 — before/after čísla jsou tvůj podpis), screenshot Langfuse trace s cenou, decisions.md highlights („zvolila jsem pgvector, protože…; reranker přidal +0.09 recall@5 za 120 ms — ponechán"), sekci **Limitations** (co schválně neřešíš — sebeuvědomění působí seniorně).

### Prezentace na pohovoru (60vteřinová verze — nauč se zpaměti)
*„I built a RAG assistant over data-platform documentation — dbt manifests plus an analytics handbook. The interesting problems were ingest and evaluation: dbt metadata is structured, so I generate context-rich chunks with header breadcrumbs, and I measure everything — hybrid retrieval with RRF plus a cross-encoder reranker took recall@5 from 0.68 to 0.87 on my annotated set. Generation is grounded with citations and a refusal path; Ragas faithfulness is 0.91, and the golden set runs nightly in CI as a regression gate. It's a FastAPI service with SSE streaming, fully traced in Langfuse with per-request cost, deployed on Azure Container Apps."* — Následné dotazy vedou přesně do kapitol, které umíš.

---

## 11.2 PROJEKT 2 — „Analytics Agent": LangGraph agent pro datovou exploraci + MCP server

### Pitch
*Agent, který odpovídá na analytické otázky nad SQL databází: prozkoumá schéma, napíše a bezpečně spustí SQL, interpretuje výsledky a vykreslí graf. Tytéž nástroje vystavuje jako MCP server pro Claude Code/Desktop. Důraz na bezpečnost (read-only sandbox, validace, limity) a evaluaci trajektorií.*

### Proč právě tohle
Text-to-SQL je nejčtitelnější agentní use-case pro tvůj profil — 10 let SQL znamená, že u něj dokážeš jít do hloubky, kam frontend-konvertité nedosáhnou (dialekty, plány dotazů, zákeřné joiny). MCP je rostoucí požadavek inzerátů a vlastní server je vzácný diferenciátor. A agent + bezpečnost + eval je přesně kombinace ze seniorních kol pohovorů.

### Data
**Chinook** (hudební e-shop, SQLite/Postgres) na vývoj + **vlastní hvězdicové schéma** (vygeneruj syntetická data: orders/customers/products, ~1M řádků přes polars) na „vážné" demo — ukážeš, že agent zvládá i schéma, které vypadá jako reálný DWH. Bonus navíc: dej agentovi k dispozici i docs z Projektu 1 (retrieval tool) — agent, který si čte dokumentaci metrik, než napíše SQL, je úroveň, kterou v portfoliích neuvidíš.

### Architektura

```mermaid
flowchart TB
    U[Otázka] --> AG{LangGraph agent}
    AG -->|tool| S[get_schema]
    AG -->|tool| Q[run_sql — sqlglot validace, read-only role, LIMIT, timeout]
    AG -->|tool| C[make_chart — plotly]
    AG -->|tool| D[search_docs — retrieval z P1]
    S & Q & C & D --> AG
    AG --> A[Odpověď + graf + použité SQL]
    subgraph MCP[MCP server — stejné tools]
        S2[get_schema] --- Q2[run_sql] --- L2[list_tables]
    end
    AG -.-> LF[Langfuse: trace trajektorie]
```

### Souborová struktura (výřez podstatného)

```
analytics-agent/
├── src/aagent/
│   ├── tools/{sql_tool.py, schema_tool.py, chart_tool.py, docs_tool.py}
│   ├── safety/{sql_guard.py}        # sqlglot validace + limity (Díl 5.3)
│   ├── graph/{state.py, nodes.py, build.py}
│   ├── mcp_server/server.py         # FastMCP nad TÝMIŽ tools
│   ├── evaluation/{tasks.py, trajectory.py, run_eval.py}
│   ├── api/…                        # FastAPI + streaming průběhu agenta
│   └── cli.py
├── data/{chinook.db, synth/generate.py}
└── …(standard: Docker, CI, README)
```

### Milníky (recyklace: Díly 2, 5, 6–8, 10)

| M | Obsah | DoD |
|---|---|---|
| M1 | Bezpečná SQL vrstva: sql_guard (sqlglot, whitelist SELECT, vynucený LIMIT, timeout) + read-only DB role | 15 útočných SQL (UPDATE, DROP, multi-statement, komentářové triky) odmítnuto; testy |
| M2 | LangGraph agent: typovaný stav, get_schema+run_sql, step limit, chyby zpět modelu | 10 jednoduchých otázek ≥ 9 správně; nevalidní SQL se samo opraví (vidět v trace) |
| M3 | chart_tool (plotly → PNG/JSON spec) + docs_tool (retrieval z P1) | multi-step otázka („tržby po měsících za 2024, vykresli, a co přesně znamená net_revenue?") projde všemi tools |
| M4 | Eval harness: 20 úloh s ověřitelnými výsledky; success rate, tool correctness, kroky, cena | success ≥ 80 %; report s rozborem selhání; jedna oprava description doložená before/after |
| M5 | MCP server nad stejnými tools + registrace v Claude Code | screenshot Claude Code používajícího tvůj server; README sekce bezpečnosti (5 vrstev) |
| M6 | API se streamingem průběhu (SSE eventy „calling get_schema…"), Docker, CI, Langfuse | compose up; trace celé trajektorie; human-in-the-loop režim (interrupt před run_sql) jako přepínač |

**Odhad:** 45–60 h.

### Prezentace na pohovoru
*„An analytics agent in LangGraph: it inspects schema, writes SQL, executes it in a sandbox, and charts results. Safety is layered — sqlglot AST validation, a read-only role, forced limits and timeouts, plus optional human-in-the-loop before execution. I evaluate trajectories, not just answers: task success, tool correctness, steps and cost per task; fixing one tool description took success from 70 to 85 percent. The same tools are exposed as an MCP server, so Claude Code can use them directly. The interesting design decision was what NOT to make agentic — schema lookup is deterministic, so it's a plain first step, not a model choice."* — Poslední věta je návnada na diskusi chain-vs-agent, ve které jsi doma.

---

## 11.3 PROJEKT 3 — „LLM Ops Cockpit": multi-provider gateway s cost/eval řízením

### Pitch
*Provozní vrstva pro LLM aplikace: jedna brána před OpenAI/Anthropic/Azure s inteligentním routingem podle složitosti, semantic cache, rate limity, guardrails a fallbacky — plus dashboard nákladů, latencí a kvality napájený z Langfuse a nightly evalů s A/B testem promptů.*

### Proč právě tohle
Zhmotňuje Díl 8 — tedy přesně tu vrstvu, kterou trh platí nejvíc a portfolia ukazují nejméně. P1 dokazuje „umím RAG", P2 „umím agenty", P3 říká „umím to **provozovat**" — dohromady je to profil senior kandidáta. A dashboard je tvoje domácí disciplína: analytika nad provozními daty.

### Data/provoz
Gateway potřebuje provoz: napoj na ni P1 a P2 (reálné workloady!) + syntetický traffic generátor (skript přehrávající golden dotazy s náhodným časováním) na demo grafy.

### Architektura

```mermaid
flowchart LR
    APP[P1 + P2 + demo UI] --> GW[Gateway FastAPI]
    GW --> RT{Router: complexity classifier}
    RT -->|simple| CHEAP[haiku / 4o-mini]
    RT -->|complex| STRONG[sonnet / 4o]
    GW --> SC[(Semantic cache — Redis)]
    GW --> GR[Guardrails: injection heuristiky, PII Presidio, moderace]
    CHEAP & STRONG --> FB[Fallback + tenacity retry]
    GW -.-> LF[(Langfuse)]
    LF --> DASH[Streamlit dashboard: cost/latence/kvalita/cache hit rate]
    EV[Nightly eval + prompt A/B] --> DASH
```

### Klíčové komponenty (vše už umíš — odkazy do knihy)
- **Gateway API:** OpenAI-kompatibilní `/v1/chat/completions` (aplikace se připojí pouhou změnou base_url — elegantní trik, zdůrazni ho) — Díl 6.
- **Router:** třífázový vývoj z úkolů 8.2 + 10.1 (heuristika → LLM → trénovaný klasifikátor) — nech v repu všechny tři s porovnáním; ta evoluce je příběh.
- **Semantic cache** s kalibrovaným prahem a verzí v klíči — úkol 8.3.
- **Guardrails:** Presidio PII masking před logy, injection heuristiky, moderace — úkol 8.4; red-team sada v CI.
- **Fallback řetěz:** provider down → sekundární → cache → čestná 503 — Díly 1.7, 2.10, 8.6.
- **Dashboard (Streamlit, `uv add streamlit`):** cost/den a /request per model, p50/p95 latence, cache hit rate, eval trend v čase, A/B výsledek promptů (dvě verze system promptu, střídání per request, Ragas na vzorku + p-hodnota rozdílu — tady zúročíš statistiku naplno).

### Milníky

| M | Obsah | DoD |
|---|---|---|
| M1 | Gateway s pass-through + Langfuse + OpenAI-kompatibilní rozhraní | P1 běží přes gateway změnou base_url; trace kompletní |
| M2 | Router (3 varianty) + fallback řetěz | tabulka kvalita/cena/latence tří routerů; výpadek primary providera přežit bez chyby uživateli |
| M3 | Semantic cache + rate limiting | hit rate ≥ 25 % na syntetickém provozu; false-positive analýza v decisions.md |
| M4 | Guardrails + red-team v CI | 15 útoků: tabulka before/after; PII nikde v trace |
| M5 | Dashboard + nightly eval + A/B promptů | dashboard GIF v README; A/B se závěrem podloženým čísly (i „no significant difference" je validní závěr — a odvážný) |
| M6 | Deploy (Azure, gateway + Redis), budget alert | veřejné demo; měsíční náklady dema < 15 € doložené screenshotem |

**Odhad:** 50–65 h.

### Prezentace na pohovoru
*„A gateway layer in front of model providers, born from a simple question: what does one request actually cost us, and can we make it cheaper without losing quality? Routing simple queries to a small model — I compared a heuristic, an LLM classifier, and a logistic-regression router over embeddings — cut cost per request by 55 % with faithfulness dropping only 0.01 on the golden set. Semantic caching adds a 30 % hit rate on FAQ-like traffic; I calibrated the similarity threshold after catching a false positive that served a wrong answer. Guardrails run Presidio for PII before anything hits logs, and a red-team suite lives in CI. The dashboard tracks cost, latency percentiles, cache hits and nightly eval trends — including a prompt A/B test with significance testing, which is my data-analytics background paying rent."*

---

## 11.4 Po dokončení: GitHub profil a CV mapování

- **Pin** všechny tři repa; profilové README se třemi řádky pitchů + odkazem na demo URL.
- **CV bullet formát:** výsledek + číslo + technologie. *„Built a production RAG service (FastAPI, pgvector, hybrid retrieval + reranking) with nightly Ragas evaluation in CI; recall@5 0.87, faithfulness 0.91, deployed on Azure Container Apps."* — tři takové bullety (jeden per projekt) jsou jádro nového CV.
- **Mapování na inzeráty:** RAG pipeline ✔ P1; agentic workflows ✔ P2; vector DB + hybrid search ✔ P1; MCP ✔ P2; evals (Ragas/LangSmith-class) ✔ P1+P3; Docker/CI-CD ✔ všechny; cost optimization & observability ✔ P3; Azure OpenAI ✔ všechny. Zbývající častá slova inzerátů (Kubernetes, TypeScript, fine-tuning) máš pokryté „conversational" úrovní z Dílů 7/9/10 — to na Applied AI role stačí, pokud jádro doložíš repem.

---
