# DÍL 15 — GENAI NA TVÉ DOMÁCÍ PŮDĚ: DATABRICKS A SNOWFLAKE

*Cíl dílu: propojit nový AI stack s platformami, na kterých pracuješ deset let. Tohle je kapitola, kterou konkurenční kandidáti nemají: umět říct „RAG jsem stavěla open-source stackem od nuly A vím, jak tytéž koncepty mapují na Databricks/Snowflake, kde už firma data má" tě staví do kategorie lidí, kteří umí vybrat řešení, ne jen nástroj, který znají. Enterprise inzeráty v AT/CZ tyhle platformy jmenují explicitně.*

## 15.1 Proč se to učit, když už umíš open-source stack

Firmy s daty v Databricks/Snowflake řeší reálné dilema: stavět GenAI vedle platformy (tvoje Díly 3–9), nebo v ní? Argumenty „v ní": data už tam jsou (žádný ETL ven = žádný nový security review), governance a přístupová práva zdědíš (Unity Catalog / Snowflake RBAC — vzpomeň ACL problém z Dílu 4.7, tady je vyřešený platformou), a provoz nese vendor. Argumenty „vedle": flexibilita, cena při velkém objemu, žádný lock-in, jemnější kontrola nad každou komponentou. Správná odpověď je kontextová — a ty budeš umět obě strany argumentu s konkréty, což je přesně definice seniority.

## 15.2 Databricks GenAI stack — mapování na koncepty z knihy

| Koncept z knihy | Databricks ekvivalent |
|---|---|
| Vektorová DB (D3) | **Mosaic AI Vector Search** — index synchronizovaný s Delta tabulkou (Delta Sync): změna dat → automatický re-embed a update indexu; řeší „stale index" failure mode z D4.7 platformně |
| LLM vrstva / gateway (D2, P3) | **Foundation Model APIs + AI Gateway / external models** — jednotný endpoint nad hostovanými i externími modely (Azure OpenAI, Anthropic), s rate limity, logováním a cost trackingem per endpoint — tvůj Projekt 3 jako managed služba (řekni to takhle na pohovoru!) |
| Agenti, tools (D5) | **Mosaic AI Agent Framework** + Unity Catalog functions jako tools (SQL/Python funkce s governancí) |
| Evaluace (D4, D8) | **Mosaic AI Agent Evaluation / MLflow evaluate** — LLM judges, review app pro lidské anotace |
| Observabilita (D8) | **MLflow Tracing** — spans pipeline kroků, obdoba Langfuse uvnitř platformy |
| Structured outputs nad daty | **`ai_query()` v SQL** — LLM volání jako SQL funkce nad celou tabulkou (batch inference bez Pythonu!) |

`ai_query` si zaslouží ukázku, protože je to most mezi tvým SQL světem a LLM:

```sql
-- Klasifikace tisíců ticketů jedním SQL příkazem (batch inference)
SELECT ticket_id,
       ai_query(
         'databricks-meta-llama-3-3-70b-instruct',
         CONCAT('Classify this support ticket into billing/technical/account/other. ',
                'Reply with the single word only. Ticket: ', ticket_text)
       ) AS category
FROM support_tickets;
```

Tenhle vzor (LLM jako sloupcová transformace v pipeline) je pro datové týmy nejpřirozenější vstup do GenAI — a ty ho umíš zasadit do kontextu: kdy stačí, a kdy potřebuješ plnohodnotnou aplikaci s evaluací a guardrails (celá tahle kniha).

## 15.3 Snowflake Cortex — totéž z druhé strany

| Koncept z knihy | Snowflake ekvivalent |
|---|---|
| LLM volání (D2) | **Cortex AISQL / `AI_COMPLETE`** (dříve `SNOWFLAKE.CORTEX.COMPLETE`) — LLM funkce přímo v SQL, včetně structured outputs (response_format s JSON schematem!) |
| Celý RAG (D3–D4) | **Cortex Search** — managed hybrid retrieval (vektor + keyword + rerank) nad tabulkou/dokumenty; přesně pipeline z D3.6–3.7 jako služba |
| Text-to-SQL agent (P2) | **Cortex Analyst** — NL dotazy nad daty přes **semantic model** (YAML definice metrik a dimenzí — datařská disciplína par excellence: kvalita semantic modelu rozhoduje o kvalitě odpovědí) |
| Embeddingy (D3) | `AI_EMBED` + typ `VECTOR` + `VECTOR_COSINE_SIMILARITY` — pgvector zážitek v Snowflake SQL |
| PII/klasifikace dokumentů | `AI_CLASSIFY`, `AI_FILTER`, `AI_EXTRACT` nad tabulkami i soubory |

```sql
-- Structured output přímo v Snowflake SQL
SELECT AI_COMPLETE(
    model => 'claude-sonnet',
    prompt => 'Extract vendor, amount and due date from: ' || invoice_text,
    response_format => {'type':'json', 'schema': {...}}       -- JSON schema jako v D2.6!
) FROM invoices;
```

Pointa obou sekcí: **koncepty z Dílů 2–8 se nezměnily** — chunking, hybrid retrieval, grounding, evaluace, cost control existují i tady, jen část z nich nese platforma. Tvoje evaluační disciplína (golden set! měření!) zůstává tvou prací vždy — žádná platforma ji za tebe neudělá, a to je věta, kterou na pohovoru u enterprise firmy vyhráváš.

## 15.4 Jak to použít v kariérním příběhu

- **Na pohovoru u firmy s Databricks/Snowflake:** „I built the full stack myself — ingestion, hybrid retrieval, evaluation, observability — so I know exactly what Cortex Search or Vector Search is doing under the hood, what to configure, and what still remains my job: golden datasets, grounding quality, cost governance." Kandidát, který zná jen managed tlačítka, tohle říct nemůže; kandidát, který zná jen open-source, nezná platformu firmy. Ty jsi průnik.
- **V současné práci:** nejrychlejší cesta k reálné „shipped LLM feature" větě do CV může vést tudy — `ai_query`/`AI_CLASSIFY` nad interním use-casem (klasifikace, sumarizace, extrakce) je malý, obhajitelný projekt uvnitř existující governance. Zvaž to paralelně s knihou.

## ✅ ÚKOLY K DÍLU 15
- [ ] **15.1 Mapovací tabulka vlastními slovy:** pro oba vendory doplň tabulky z 15.2/15.3 o sloupec „co zůstává mou prací" (eval, prompty, golden set, cost governance…). *DoD:* v decisions.md; použitelné jako podklad k pohovoru.
- [ ] **15.2 Trial experiment (volitelné, ale silné):** ve free trialu Snowflake nebo Databricks zopakuj mini-RAG: nahraj 50 dokumentů z korpusu P1, postav Cortex Search / Vector Search index, polož 10 dotazů z golden setu a porovnej retrieval s tvým open-source stackem. *DoD:* krátký porovnávací zápis (kvalita/úsilí/cena/lock-in) — unikátní blogpost/README materiál, který nemá skoro nikdo.
- [ ] **15.3 Interní use-case návrh:** jednostránkový návrh LLM featury ve tvé současné firmě postavené na platformě, kterou už máte (à la memo z úkolu 10.2). *DoD:* memo existuje; ideálně odprezentované — i odmítnutý návrh je STAR příběh.

## 🎤 Interview check — Díl 15
1. We're a Snowflake shop — would you build RAG with Cortex Search or your own stack? Walk me through the decision.
2. What does a managed vector search actually solve for you, and what remains your responsibility no matter what?
3. How would you ship a first LLM feature inside an enterprise data platform with minimal security review friction?

---
