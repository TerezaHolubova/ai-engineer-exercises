# Checklist průběhu (žije v gitu; odškrtává /ukol a /tyden)

## Úkoly — Díl 1 (T1–T2)
- [x] 1.1 Refaktoring skriptu na typovaný modul (mypy + ruff čisté)
- [ ] 1.2 Pydantic modely domény RAG + Settings
- [ ] 1.3 Async fan-out se Semaphore
- [ ] 1.4 Tenacity retry s backoffem (respx testy)
- [ ] 1.5 Testovací kata: 15+ testů, coverage ≥ 80 %
- [ ] 1.6 Self code-review → NOTES.md

## Úkoly — Díl 2 (T2)
- [ ] 2.1 Token lab: CZ/EN poměr + estimate_cost
- [ ] ⏭ 2.2 Sampling experiment
- [ ] 2.3 complete_structured ručně → instructor
- [ ] 2.4 Tool calling smyčka
- [ ] ⏭ 2.5 Streaming CLI chat
- [ ] 2.6 Multi-provider vrstva s fallbackem

## Úkoly — Díl 3 (T3)
- [ ] 3.1 Embedding pipeline (bge-m3, batch, parquet)
- [ ] 3.2 pgvector: load + HNSW + async dotazy
- [ ] 3.3 BM25 + hybrid s RRF (+ unit testy RRF)
- [ ] 3.4 Retrieval eval: 30 dotazů → tabulka metod
- [ ] ⏭ 3.5 Qdrant srovnání (znáš — jen 3 věty do NOTES.md)
- [ ] 3.6 Reranker: metriky + latence → verdikt

## Úkoly — Díl 4 (T4)
- [ ] 4.1 Ingest pipeline (Docling, dedup, typer CLI)
- [ ] 4.2 Tři chunking strategie + měření
- [ ] 4.3 RAG e2e s citacemi + streaming + „nevím"
- [ ] 4.4 Golden dataset v50
- [ ] 4.5 Ragas eval + report (faithfulness > 0.85)
- [ ] ⏭ 4.6 Pokročilý pattern s důkazem

## Úkoly — Díl 5 (T8)
- [ ] 5.1 Chain vs agent (zkráceně: 6 otázek)
- [ ] 5.2 Produkční LangGraph agent
- [ ] 5.3 Vlastní MCP server + Claude Code důkaz
- [ ] 5.4 Agent eval harness (success ≥ 80 %)

## Úkoly — Díl 6 (T5)
- [ ] 6.1 RAG jako API (SSE, auth, rate limit)
- [ ] 6.2 Testovací sada API (12+ testů, bez sítě)
- [ ] ⏭ 6.3 Zátěžový mini-test (teorii si přečti!)

## Úkoly — Díl 7 (T6–T7)
- [ ] 7.1 Multi-stage Dockerfile + compose
- [ ] 7.2 CI pipeline + branch protection
- [ ] ⏭ 7.3 Build & push ghcr.io (stačí v rámci P1)

## Úkoly — Díl 8 (T9, essentials)
- [ ] 8.1 Langfuse tracing e2e + request_id
- [ ] ⏭ 8.2 Cost router (→ P3-lite)
- [ ] ⏭ 8.3 Semantic cache (→ P3-lite)
- [ ] 8.4 Red-team 10 útoků + guardrails
- [ ] 8.5 Nightly eval workflow s regresním prahem

## Úkoly — Díl 9 (T7 + T11)
- [ ] 9.1 Azure OpenAI klient (eval parita)
- [ ] 9.2 Deploy P1 na Container Apps
- [ ] 9.3 Key Vault + OIDC (zjednodušeně)
- [ ] ⏭ 9.4 IaC (po podpisu)

## Úkoly — Díl 10 (⏭ celý; teorii 10.3–10.4 přečíst!)
- [ ] ⏭ 10.1 Trénovaný router
- [ ] ⏭ 10.2 Fine-tune memo

## Úkoly — Díly 14–16
- [ ] 14.1 Chat UI pro P1 (T7)
- [ ] ⏭ 14.2 Dashboard P3
- [ ] ⏭ 14.3 Agent průběh UI P2
- [ ] 16.1 CLAUDE.md pro repa (T1)
- [ ] 16.2 60s odpověď „AI coding tools" (T11)
- [ ] ⏭ 16.3 Informační dieta (po podpisu)
- [ ] 16.4 LinkedIn post o P1 (T7)

## Claude Code manuál (postupně dle CC-8.1)
- [ ] CC-1.1–1.3 (T1) · [ ] CC-2.1–2.2 (T1) · [ ] CC-3.1 /eval-run (T5)
- [ ] CC-3.2 /pr-prep (T5) · [ ] CC-4.1–4.4 hooky (T4) · [ ] CC-5.1–5.3 subagenti (T7–T9)
- [ ] CC-6.1 MCP z P2 (T10) · [ ] CC-7.1 AI review v CI (T9)

## Portfolio P1 — DataDocs Assistant (jádro do 15. 8., hotovo T7)
- [ ] M1 Ingest (T3) · [ ] M2 Hybrid+rerank (T4) · [ ] M3 Generation+citace (T4)
- [ ] M4 Golden+Ragas (T5) · [ ] M5 API+Docker+CI (T6) · [ ] M6 Deploy+GIF (T7)

## Portfolio P2 — Analytics Agent (hotovo T10)
- [ ] M1 SQL guard (T8) · [ ] M2 Agent (T8) · [ ] M3 chart_tool (T9)
- [ ] M4 Trajectory eval (T9) · [ ] M5 MCP server (T10) · [ ] M6 Docker/CI+README (T10)

## Portfolio P3-lite — STRETCH (T12)
- [ ] M1 Gateway+Langfuse · [ ] M2 Router+fallback · [ ] M3 Mini dashboard

## Kariéra
- [ ] CV hotové (do 14. 8.) · [ ] LinkedIn přepsaný (do 14. 8.) · [ ] Alerty (do 10. 8.)
- [ ] Batch 1 (15. 8.) · [ ] Batch 2 (1. 9.) · [ ] Batch 3 (15. 9.)
- [ ] 6 STAR příběhů (do konce T8) · [ ] Pitch P1 (T7) · [ ] Pitch P2 (T10)
- [ ] 4× system design nahlas (T9–T11) · [ ] Mock #1 (T9) · [ ] Mock #2 (T11)
- [ ] Reference domluvené (do konce září)

## Finální brána
- [ ] SMLOUVA podepsána (≤ 15. 10.) · [ ] Výpověď podána (≤ 27. 10.)
