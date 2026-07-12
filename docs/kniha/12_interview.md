# PART 12 — THE INTERVIEW CHAPTER (in English)

*This chapter is in English on purpose: your interviews in Vienna, Prague and remote-EU will be. Read it aloud. Practice the model answers until they are yours — then change the wording so they don't sound rehearsed. Everything here maps back to earlier chapters; if an answer feels shaky, the chapter reference tells you where to go.*

## 12.1 The interview process for Applied AI Engineer roles in the EU

A typical loop runs **3–5 stages over 2–6 weeks**:

1. **Recruiter screen (30 min).** Motivation, salary expectations, notice period, language requirements (Vienna: some roles require German, many are English-only — ask early), work permit status. Prepare a 90-second career story: *10 years in data analytics → started shipping LLM features → built three production-grade AI systems (show, don't claim)*. Have a salary range ready (see 12.7).
2. **Technical screen or take-home.** Roughly a third of companies use take-homes; the most common archetypes are: build a small **RAG system** over provided documents (the most frequent by far), an **agentic/tool-calling** task, a document-extraction pipeline, or an eval/LLM-as-judge task. Live screens are usually 60 minutes of LLM fundamentals + Python.
3. **Technical deep-dive (60 min).** RAG judgment, retrieval and evaluation reasoning, production war stories, sometimes debugging code together.
4. **System design (45–60 min).** "Design a RAG system for X" or "design an LLM feature for our product." Section 12.4 gives you the full playbook.
5. **Behavioral / hiring manager (30–45 min).** STAR stories, project walk-through, team fit, stakeholder communication — your strongest round if you prepare it (12.5).

General truths: the **format** trips up more candidates than the content — practice talking while writing on a shared doc/whiteboard early; interviewers consistently reward candidates who name concrete tools and concrete numbers ("recall@5 went from 0.68 to 0.87") over fluent abstract talkers; and "I considered X but chose Y because Z" beats "I used Y" every single time.

## 12.2 Technical questions with model answers

Practice these aloud. Each answer is deliberately 30–60 seconds — long enough to show depth, short enough to invite follow-ups you can win.

### LLM fundamentals (Part 2)

**Q: Explain how a transformer generates text.**
*A:* "The input is tokenized and embedded; then dozens of transformer layers apply self-attention — each token computes query, key and value vectors, and attends to other tokens weighted by query-key similarity — plus feed-forward layers. The output layer produces a probability distribution over the vocabulary, a sampling strategy picks one token, and the whole thing repeats autoregressively. Two practical consequences I design around daily: attention cost grows with context length, which is why prompt caching and careful context assembly matter; and the model only ever predicts plausible next tokens, which is why grounding via RAG matters."

**Q: What does temperature do? Is temperature 0 deterministic?**
*A:* "Temperature scales the logits before softmax. At zero you effectively get greedy decoding — the most probable token every time. I use 0–0.2 for extraction, classification and RAG answers, higher for creative generation. It's *mostly* deterministic but not guaranteed — GPU parallelism and model updates can change outputs — so I never build logic on exact-string outputs; I validate against a schema instead."

**Q: How do you get reliable structured output from an LLM?**
*A:* "Three layers. Native structured outputs where the API supports constrained decoding against a JSON schema — that's the strongest guarantee. On top of that, Pydantic validation of everything that comes back. And a repair loop: if validation fails, I send the validation error back to the model and retry once or twice. In production I log the failure rate — if a prompt has more than a few percent invalid outputs, the prompt or schema is the problem, not the retry."

**Q: How do you handle provider rate limits and outages?**
*A:* "Retries with exponential backoff and jitter — tenacity in Python — on 429s and 5xx only, never on 4xx. Above that, a fallback chain: secondary provider behind the same interface, then semantic cache, then an honest 503 with Retry-After. And rate limiting on my own API so one client can't exhaust the budget for everyone."

### Retrieval & RAG (Parts 3–4)

**Q: Design the retrieval layer for a document assistant.**
*A:* "Hybrid retrieval: dense embeddings for semantics plus BM25 for exact matches — names, IDs, error codes — fused with Reciprocal Rank Fusion, which combines rankings rather than incomparable scores. Then a cross-encoder reranker over the top 20 candidates to get precision in the top 5. In my DataDocs project this pipeline took recall@5 from 0.68 to 0.87 versus dense-only. I'd choose pgvector if there's existing Postgres, a dedicated store like Qdrant at larger scale or for advanced filtering."

**Q: Your RAG system gives wrong answers. Walk me through your diagnosis.**
*A:* "I split the problem: retrieval or generation. Retrieval first, because it's cheap to measure — recall@k against my annotated set. If context recall is low, it's chunking, embeddings, or missing hybrid search. If retrieval is fine but faithfulness is low, it's generation — I tighten grounding instructions, reduce the number of chunks, check for lost-in-the-middle effects. And there's a third case people miss: everything scores high but users are unhappy — that's usually stale or wrong source data, or a golden set that doesn't represent real queries. The RAG triad — faithfulness, answer relevancy, context precision/recall — localizes which case I'm in."

**Q: How do you choose a chunking strategy?**
*A:* "By measuring, not by taste. I implement a fixed-size baseline, then structure-aware chunking that follows document structure with header breadcrumbs attached to each chunk, and I compare recall@k on an annotated query set. Structure-aware usually wins on documentation. Two patterns worth their complexity: parent-document retrieval — search small chunks, feed the model the parent section — and contextual enrichment, prepending a short generated context to each chunk."

**Q: RAG vs fine-tuning vs long context?**
*A:* "Knowledge goes in RAG: it's updatable in minutes, auditable via citations, and access-controllable. Fine-tuning changes *behavior* — style, format, narrow-task reliability — not knowledge, and only makes sense with hundreds of good examples and a repeated task at volume. Long context works for a handful of documents but you pay per query, latency grows, and lost-in-the-middle hurts accuracy. In practice: prompt first, then RAG, and fine-tuning last — and most of the time, never."

### Agents & MCP (Part 5)

**Q: When is an agent the wrong architecture?**
*A:* "When the path to the goal is known upfront. A fixed chain is cheaper, faster, deterministic and testable. Agents earn their cost when intermediate results determine next steps — data exploration is my canonical example: the second query depends on the first result. Even then I constrain them: typed state, hard step limits, tool errors returned to the model, human-in-the-loop before destructive actions. My analytics agent deliberately keeps schema inspection as a plain first step — not everything in an agent should be agentic."

**Q: How do you make text-to-SQL safe?**
*A:* "Defense in depth, five layers: AST-level validation with sqlglot — only SELECT, no write nodes anywhere in the tree; a read-only database role, so even a parser bypass can't write; enforced row limits and statement timeouts; full logging of every generated query; and optional human approval before execution. The read-only role is the one that matters most — never trust a single validation layer."

**Q: What is MCP and why does it matter?**
*A:* "Model Context Protocol — an open standard for connecting AI applications to tools and data, originally from Anthropic, now broadly adopted. It solves the N-times-M integration problem: one MCP server exposing tools, resources and prompts works with any MCP client — Claude Code, IDEs, custom agents. I built one exposing safe SQL tools over an analytics database; the same implementation serves my LangGraph agent directly and any MCP host. Security-wise I treat servers as dependencies: least-privilege credentials, and tool results handled as untrusted data because of indirect prompt injection."

### Production (Parts 6–9)

**Q: How do you know a prompt change made the product better?**
*A:* "The same way I'd know about a code change: a regression gate. A versioned golden dataset — real queries, ground-truth answers, deliberately including unanswerable and adversarial cases — evaluated with retrieval metrics plus LLM-as-judge metrics like faithfulness. Fast subset on PRs that touch prompts, full nightly run, build fails on threshold regression. Prompts are software; they go through CI like software."

**Q: Your LLM bill doubled month-over-month. What do you do?**
*A:* "First, look — per-request cost by endpoint and model in the traces; without attribution everything else is guessing. Usually it's one of: a prompt that grew, a retrieval change stuffing more context, traffic mix shifting, or a fallback silently routing everything to the expensive model. Fixes in order of leverage: route simple queries to a small model — my gateway project cut cost 55 % that way with a 0.01 faithfulness drop; prompt caching by keeping static content first; semantic caching for repeatable queries; shorter outputs. And a budget alert so I learn about the next doubling from a notification, not an invoice."

**Q: Walk me through your deployment.**
*A:* "Multi-stage Docker build pinned by a lock file, image tagged with the commit SHA, pushed from CI. GitHub Actions authenticates to Azure via OIDC — no long-lived secrets. Azure Container Apps runs it with health probes and autoscaling; secrets come from Key Vault via managed identity, so no keys in config anywhere. Rollback is activating the previous revision. Build once, deploy many."

## 12.3 Live coding — what to expect and how to behave

Expect practical tasks, not LeetCode: implement a chunking function, a retry wrapper, RRF fusion (learn to write it from memory — 10 lines, huge signal), a small tool-calling loop, or debug a given RAG function. With AI-assisted rounds (increasingly common — you'll be *allowed* or *required* to use an assistant), the skill being tested is whether you can specify, verify and correct — narrate your prompts and your verification steps.

Behavior that scores: **think aloud** ("I'll tokenize by tokens, not characters, because chunk budgets are token budgets"); state assumptions and edge cases before coding ("empty input, overlap ≥ size — I'll raise"); write a quick test or example call at the end unprompted; when stuck, say what you'd look up and why — honesty about the boundary of your knowledge reads as senior, bluffing reads as junior.

## 12.4 System design — the playbook

The prompt will be some variant of *"Design an assistant over [X] for [users], at [scale]."* Use this structure and drive the conversation:

1. **Requirements (5 min).** Ask before drawing: Who are the users and what's a typical query? Data sources, size, update frequency? Latency and cost expectations? Access control needed? Failure tolerance — what's the cost of a wrong answer? (Asking about wrong-answer cost immediately signals production experience.)
2. **High-level shape (5 min).** Draw the two loops: offline ingest (parse → chunk → embed → index) and online query (rewrite → hybrid retrieve → rerank → grounded generation → stream). Say explicitly: "I'll start with a workflow, not an agent, and add agency only where evaluation shows multi-step reasoning is needed."
3. **Deep-dives — let them pick, be ready for all:** chunking trade-offs; hybrid + RRF + reranking; evaluation (golden set, RAG triad, CI gate); cost (routing, caching); security (indirect injection from documents, ACL-filtered retrieval, PII in logs); scale (index sharding, cache, autoscaling); failure modes (provider outage → fallback chain, stale index → incremental re-ingest).
4. **Trade-offs summary (2 min).** "For v1 I'd cut query rewriting and the reranker, ship with hybrid retrieval and a 50-question golden set, and let eval data drive what we add." Ending with a prioritized v1 is the strongest possible close.

Practice runs (whiteboard, 30 min each, out loud): support assistant over 10k help articles; contract-analysis tool for a legal team (ACL! citations!); analytics copilot over a DWH (your home turf); internal search over wiki + Slack + tickets at 10M documents.

## 12.5 Behavioral round — STAR stories to prepare

Prepare six stories, written down, 2 minutes each, with a number in the Result. Your material:

1. **Shipped something measurable** → any portfolio project milestone (recall improvement, cost cut, eval gate catching a regression).
2. **Debugging war story** → e.g., the blocked event loop demonstration, a false-positive semantic cache hit that served a wrong answer, PDF parsing garbage discovered by eval.
3. **Disagreement / pushback** → you have a documented habit of verifying technical claims and pushing back with evidence; pick a concrete case, frame it as "evidence over opinion, relationship intact."
4. **Stakeholder communication** → ten years of explaining data to non-technical audiences; adapt one story to "explaining LLM limitations and setting expectations."
5. **Learning fast** → this very transition: structured curriculum, golden datasets before features, everything measured — the *way* you learned is itself the story.
6. **Mistake you made** → pick a real one with a real fix and a changed habit (e.g., trusted a tutorial threshold, shipped, measured, got burned, now calibrates everything).

**Presenting a project (the "walk me through something you built" round):** lead with the problem and the user, not the tech stack; give the architecture in three sentences; then spend your time on **two decisions and one failure** — decisions show judgment, the failure plus fix shows honesty and process. Close with what you'd do differently. Your `docs/decisions.md` files are literally this preparation done in advance.

## 12.6 Your unfair advantages — say these things

Don't let the interview frame you as a junior AI engineer. You are a senior data professional with a new stack, and these are the sentences that reframe it:

- **On data:** "Most RAG systems fail on ingestion and data quality, not on the model. I've spent ten years on exactly that problem — messy sources, freshness, lineage, governance."
- **On SQL/agents:** "I've written SQL for a decade, which is why my text-to-SQL agent is safe — I know how these queries break, and I validate at the AST level with a read-only role beneath it."
- **On evaluation:** "Evaluation is applied statistics — baselines, metrics, significance. That's been my day job. I A/B tested prompts with significance testing because eyeballing three examples isn't evidence."
- **On the enterprise:** "I come from Snowflake, Databricks and Azure DevOps environments — I know how enterprise data platforms, permissions and release processes actually work."
- **On stakeholders:** "I've spent years translating between data and business. Translating between model capabilities and product expectations is the same job with a new vocabulary."

## 12.7 Offers, salary, and market notes (AT/CZ/remote-EU)

- **Vienna:** advertised minimums follow the IT collective agreement (KV) and real offers typically land above them; salaries are paid in 14 installments (13th/14th month). Expect mid-level Applied AI ranges roughly €55–75k, senior €75–100k+ gross/year depending on company type; always ask whether the stated figure is KV minimum or actual budget. German helps but many AI roles are English-only — filter early.
- **Czech Republic:** wide spread; product companies and AI-focused startups pay 90–150k+ CZK/month for engineers who can ship LLM systems to production; contract/remote roles go higher. Your combination (data platform depth + production AI) sits at the top of the local distribution — anchor accordingly.
- **Remote-EU:** the widest range and the most competition; portfolio with public demos and eval numbers matters most here, because it substitutes for local references.
- Negotiation basics: give a range, anchor on the value of the rare combination (data + AI + production), and get competing processes running in parallel — the calendar is your best negotiator.

## 12.8 Questions to ask them (pick 3–4; they are also your due-diligence)

- "How do you evaluate LLM output quality today — is there a golden dataset and a regression gate, or is it vibes?" (Their answer tells you the maturity of the team.)
- "What does the path from prompt change to production look like?"
- "How do you track and control inference cost?"
- "What's the observability stack for AI features?"
- "What share of the role is building new AI features versus operating existing ones?"
- "Who owns the data the AI features consume, and how good is it?" (Your background makes this question land with weight.)
- "What has been your worst AI-feature incident so far?" (Great signal, great conversation.)

---
