# DÍL 13 — ROADMAPA A MASTER CHECKLIST

*Poslední díl spojuje všechno do jednoho plánu s termíny, týdenní strukturou a checklisty. Až bude všechno níže zaškrtnuté, jsi připravená — ne „snad", ale doložitelně.*

## 13.1 Celkový plán — 22 týdnů při ~10–12 h týdně

Fáze na sebe navazují stejně jako díly knihy; každá končí měřitelným milníkem. Při větší časové dotaci se fáze zkracují úměrně — pořadí neměň.

| Fáze | Týdny | Obsah | Milník na konci |
|---|---|---|---|
| 0 — Setup | 1 | prostředí (Díl 0.3), repo, API klíče | `uv run pytest` běží; první commit |
| 1 — Řemeslo | 2–4 | Díly 1–2 + úkoly | LLM vrstva s retry/fallback/structured outputs, testovaná |
| 2 — Retrieval & RAG | 5–9 | Díly 3–4 + úkoly; **start P1** | eval tabulka retrievalu; RAG s citacemi; golden v50 |
| 3 — Agenti | 10–12 | Díl 5 + úkoly; **start P2** | LangGraph agent + vlastní MCP server + agent eval |
| 4 — Produkce | 13–17 | Díly 6–9 + úkoly; **dokončení P1, P2; start P3** | P1 nasazený na Azure s nightly evalem; P2 hotový |
| 5 — Dotažení | 18–19 | Díl 10; **dokončení P3**; GitHub profil, CV, LinkedIn | tři pinned repa s demy; CV s třemi metrickými bullety |
| 6 — Job hunt | 20–22+ | Díl 12: mock interviews, aplikace, iterace | ≥ 20 aplikací; ≥ 2 mock system design; první kola běží |

Poznámky k realitě: fáze 2 je nejtěžší kognitivně (nejvíc nového naráz) — neplánuj do ní dovolenou ani závody; job hunt začni **dřív, než se cítíš „hotová"** (týden 18–19 klidně první aplikace — proces trvá týdny a první pohovory jsou trénink); a pravidlo nedokončenosti: lepší 3 projekty na 85 % s evalem a README než 1 na 100 % a 2 rozestavěné.

## 13.2 Týdenní rytmus (návrh, přizpůsob tréninku)

- **Po + St večer (2×1,5 h):** teorie aktuálního dílu + malé úkoly.
- **Čt večer (1,5 h):** projektová práce (aktuální milník).
- **So dopoledne (3–4 h):** hluboký blok — projektový milník, měření, refaktoring.
- **Ne (30 min):** commit/PR úklid, aktualizace decisions.md, plán týdne, ✔ v checklistech níže.
- Průběžně od fáze 3: **1× týdně nahlas anglicky** jedna odpověď z interview checků (klidně do diktafonu — Wispr máš).

## 13.3 MASTER CHECKLIST

### Teorie (umím vysvětlit nahlas, anglicky, bez přípravy)
- [ ] Transformer, attention, autoregrese, KV cache a proč statické části promptu dopředu (D2)
- [ ] Tokenizace, context window, lost-in-the-middle, ekonomika input/output tokenů (D2)
- [ ] Temperature/top-p; proč T=0 není plný determinismus (D2)
- [ ] Structured outputs: constrained decoding vs validate-and-retry (D2)
- [ ] Tool calling smyčka a pravidla návrhu tools (D2)
- [ ] Embeddingy: co zachycují, co ztrácejí, proč nejsou přenositelné mezi modely (D3)
- [ ] HNSW intuice + ef_search trade-off; kvantizace (D3)
- [ ] BM25 vs dense; hybrid + RRF (napíšu zpaměti); cross-encoder reranking (D3)
- [ ] Retrieval metriky: recall@k, MRR, precision — a proč recall vede (D3)
- [ ] Chunking strategie a jak mezi nimi rozhodnout měřením (D4)
- [ ] RAG triáda + diagnostický strom retrieval/generation/data (D4)
- [ ] Golden dataset: složení, verzování, propojení do CI (D4, D8)
- [ ] LLM-as-judge hygiena: rubriky, kalibrace, biasy (D4)
- [ ] RAG vs fine-tuning vs long context — rozhodovací rámec (D4, D10)
- [ ] Chain vs agent; cena agentnosti; mezistupně (routing, orchestrator-workers) (D5)
- [ ] LangGraph: stav, uzly, hrany, checkpointing, human-in-the-loop (D5)
- [ ] Text-to-SQL bezpečnost — pět vrstev (D5)
- [ ] MCP: host/client/server, tools/resources/prompts, transporty, rizika (D5)
- [ ] FastAPI: DI, lifespan, SSE streaming + error uvnitř streamu (D6)
- [ ] Docker: multi-stage, vrstvy a cache, non-root, lock file → reprodukovatelnost (D7)
- [ ] CI/CD: PR brána, build-once-deploy-many, rollback, OIDC (D7, D9)
- [ ] LLM observabilita: traces vs logy, cost attribution, percentily latence (D8)
- [ ] Nákladové páky v pořadí: měření → menší model → routing → prompt cache → semantic cache → kratší výstupy → batch (D8)
- [ ] Prompt injection přímá/nepřímá + obrana do hloubky; OWASP LLM Top 10 (D8)
- [ ] PII (Presidio), GDPR/EU AI Act jednou větou, ACL v retrievalu (D8)
- [ ] Azure OpenAI vs OpenAI; managed identity; Container Apps trade-offy (D9)
- [ ] Precision/recall/F1, baseline, overfitting, threshold trade-off (D10)
- [ ] Fine-tuning: kdy ano, kdy ne, LoRA jednou větou (D10)

### Úkoly (kód v repu, testy zelené)
- [ ] Blok D1: 1.1–1.6 (typovaný modul, Pydantic schémata, async fan-out, tenacity, testy, self-review)
- [ ] Blok D2: 2.1–2.6 (token lab, sampling, structured, tool loop, streaming CLI, multi-provider)
- [ ] Blok D3: 3.1–3.6 (embedding pipeline, pgvector, hybrid+RRF, retrieval eval, Qdrant, reranker)
- [ ] Blok D4: 4.1–4.6 (ingest, chunking bake-off, RAG e2e, golden v50, Ragas report, pokročilý pattern s důkazem)
- [ ] Blok D5: 5.1–5.4 (chain vs agent, produkční agent, MCP server, agent eval)
- [ ] Blok D6: 6.1–6.3 (API, testy, zátěžový mini-test)
- [ ] Blok D7: 7.1–7.3 (dockerizace, CI, registry)
- [ ] Blok D8: 8.1–8.5 (Langfuse, routing s měřením, semantic cache, red-team+guardrails, nightly eval)
- [ ] Blok D9: 9.1–9.3 (+9.4 bonus) (Azure klient, ACA deploy, Key Vault+OIDC)
- [ ] Blok D10: 10.1–10.2 (trénovaný router, fine-tune memo)

### Portfolio (veřejné, pinned, s demem)
- [ ] **P1 DataDocs Assistant:** M1–M6 ✔; eval tabulka v README; veřejná URL; Langfuse screenshot
- [ ] **P2 Analytics Agent:** M1–M6 ✔; trajectory eval report; MCP server + Claude Code důkaz; bezpečnostní sekce
- [ ] **P3 LLM Ops Cockpit:** M1–M6 ✔; dashboard GIF; routing úspora doložená; A/B promptů se závěrem
- [ ] Všechna tři: `docker compose up` funguje na čistém stroji; decisions.md; Limitations sekce; CI zelená
- [ ] GitHub profil README se třemi pitchi a odkazy na dema

### Kariérní artefakty
- [ ] CV: title „Applied AI Engineer", tři metrické bullety (D11.4), ATS klíčová slova z inzerátů (RAG, LangGraph, MCP, FastAPI, pgvector/Qdrant, Ragas, Langfuse, Docker, GitHub Actions, Azure OpenAI)
- [ ] LinkedIn: headline + About přepsané; Featured = tři repa
- [ ] 6 STAR příběhů napsaných a vyzkoušených nahlas (D12.5)
- [ ] 60s pitche všech tří projektů zpaměti (D11)
- [ ] 4 system design cvičení odchozená nahlas u tabule (D12.4)
- [ ] 2+ mock interview (kamarád z oboru / AI mock / nahrávka sebe sama s kritikou)
- [ ] Sledované zdroje inzerátů: LinkedIn (AT+CZ+remote), karriere.at, devjobs.at, StepStone, jobs.cz, startupjobs.cz — uložená hledání + alerty

## 13.4 Finální „job-ready" verifikace

Odpověz si popravdě; každé „ne" ukazuje na konkrétní díl:

- [ ] Navrhnu u tabule RAG systém včetně evaluace a v1 prioritizace — plynule, anglicky (D4, D12.4)
- [ ] Napíšu zpaměti RRF a tool-calling smyčku (D3, D2)
- [ ] Umím říct tři příběhy s čísly: recall zlepšení, cost úspora, zachycená regrese (P1–P3)
- [ ] Zvládnu 3hodinový take-home „RAG nad přiloženými dokumenty" bez paniky — protože jsem ho v podstatě už postavila (P1)
- [ ] Na otázku „jak víte, že vaše změna pomohla?" odpovídám procesem: golden set → CI brána → nightly (D8)
- [ ] Umím obhájit každé rozhodnutí ve svých repech, včetně toho, co jsem schválně vynechala
- [ ] Můj datový background prodávám jako výhodu pěti větami z D12.6 — automaticky, ne omluvně

## 13.5 Závěr

Trh nehledá lidi, kteří viděli všechna dema — hledá lidi, kteří dokážou dodat **spolehlivý, měřitelný, cost-controlled AI systém** a obhájit každé rozhodnutí v něm. Tahle kniha tě vedla přesně k tomu: každý pojem má u tebe kód, každý kód má test, každé tvrzení má číslo a každé číslo má příběh na pohovor.

Tvoje výchozí pozice je silnější, než se ti při čtení inzerátů bude zdát: deset let s daty je vzácnost mezi AI inženýry, ne handicap. Vytrvalost na dlouhé tratě trénuješ jinde — tady platí stejné pravidlo: konzistentní týdny porazí heroické víkendy.

Hodně štěstí ve Vídni, v Praze i na dálku. A až podepíšeš nabídku — vrať se k decisions.md a připiš poslední řádek. 🏁

---
