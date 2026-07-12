# DÍL 16 — AI-ASSISTED DEVELOPMENT A JAK ZŮSTAT AKTUÁLNÍ

*Cíl dílu: dvě meta-dovednosti, které kniha zatím používala mlčky. Za prvé: vyvíjet s AI asistenty tak, aby ses zrychlovala A zároveň učila (a uměla o tom mluvit na pohovoru — „how do you use AI coding tools" je dnes standardní otázka, špatná odpověď reálně diskvalifikuje oběma směry). Za druhé: obor se překlápí po měsících — potřebuješ udržitelný systém, jak zůstat aktuální po zbytek kariéry, ne jen po dobu čtení téhle knihy.*

## 16.1 Claude Code jako profesionální nástroj, ne autor

Používáš Claude Code denně — teď z toho udělej disciplínu, kterou obhájíš před seniorním interviewerem:

**Dělba práce, která funguje (a kterou vyprávěj na pohovoru):**
- **Ty vlastníš:** architekturu, datové kontrakty (Pydantic modely!), bezpečnostní rozhodnutí, eval kritéria, review. — *„I own the design and the definition of done."*
- **Asistent dostává:** boilerplate, testy k hotovému kódu, refaktoring podle tvého vzoru, vysvětlení cizího kódu, první návrh, který zredakuješ. — *„It's a very fast pair programmer with no memory of our production incidents."*
- **Železné pravidlo z Dílu 0 platí dál:** nemergneš řádek, který neumíš vysvětlit. Na pohovoru budeš u tabule sama — a „AI-generated codebase, kterému autor nerozumí" je dnes vyhazovací signál číslo jedna při review take-home úkolů.

**Pracovní postupy, které dělají rozdíl:**
- **Spec-first:** než necháš generovat, napiš 5–10 řádků specifikace (vstupy, výstupy, chování na chybách, co je mimo rozsah) — do promptu i do docstringu. Vedlejší efekt: právě ses naučila psát dobrá zadání, což je tatáž dovednost jako psát dobré prompty a dobré tickety.
- **`CLAUDE.md` / kontext repa:** udržuj v repu soubor s konvencemi (struktura vrstev z D1.4, „pydantic v2 only", „httpx, ne requests", „testy s respx") — asistent pak generuje kód konzistentní s knihou místo průměru internetu. Tenhle soubor je mimochodem skvělý artefakt do portfolia: ukazuje, že umíš standardizovat tým, byť jednočlenný.
- **Test-first s asistentem obráceně:** nech ho napsat testy k TVÉ specifikaci, pak piš implementaci sama (učení), nebo naopak u boilerplate. Střídej vědomě podle toho, co se z úlohy chceš naučit.
- **Review prompt jako rituál:** „review as a strict senior engineer; list issues by severity; no praise" na každý větší kus — úkol 1.6 z toho udělal návyk, tady ho povyšuješ na proces.
- **Bezpečnostní hygiena:** žádné reálné klíče/PII do promptů; u firemního kódu respektuj firemní politiku nástrojů (na pohovoru se ptej na jejich — otázka „what's your AI-tooling policy?" je legitimní a signalizuje zralost).

**Anti-patterny (pojmenuj je nahlas, získáš důvěru):** „vibe-coding" bez specifikace a bez čtení výsledku; akceptování kódu, který prochází testy, ale nikdo neví proč; nechat asistenta „opravovat" flaky testy zeslabováním asercí; generovat celé architektury na jeden prompt.

## 16.2 Jak zůstat aktuální — udržitelný systém (60–90 min týdně)

Zásada: **sleduj primární zdroje a měň málo.** Hype cyklus vyprodukuje deset „revolucí" ročně; do produkce (a tvého stacku) doputují jedna dvě. Tvůj systém:

**Týdenní vstupy (vyber si ~3, ne všechno):**
- Engineering blogy vendorů, jejichž nástroje používáš: **Anthropic** (patterny jako „building effective agents" a contextual retrieval vzešly odsud), **OpenAI**, **LangChain/LangGraph blog**, **Qdrant/pgvector release notes**.
- Jeden kurátorovaný newsletter/digest tvého výběru (např. Latent Space nebo obdobný AI-engineering digest) — na periferní přehled, ne na hluboké studium.
- Release notes knihoven z tvých lock files při upgradech — nejpodceňovanější „newsletter" vůbec: čteš jen to, co se tě reálně týká.

**Filtr na novinky (tři otázky, pak teprve čas):** (1) Řeší to problém, který mám v evalu/nákladech/provozu? (2) Je za tím vendor/tým, který to bude udržovat za rok? (3) Můžu to ověřit na svém golden setu za odpoledne? — Dvě ne = záložka, ne akce. Tvoje výhoda: **máš měřicí infrastrukturu** (golden set, eval v CI), takže novinky testuješ za hodiny a rozhoduje číslo, ne Twitter.

**Čtvrtletní rytmus:** jeden hlubší ponor (nový pattern, nová knihovna) → mini-experiment ve cvičném repu → tři odstavce do decisions.md nebo krátký LinkedIn post (viditelnost při hledání práce zdarma). Jednou za kvartál projdi 10 čerstvých inzerátů své cílové role a porovnej s master checklistem — trh je nejlepší osnova, tahle kniha vznikla stejně.

## 16.3 Komunita a viditelnost (mini-kapitola, velký pákový efekt)

Referral zvyšuje šanci na pohovor řádově; viditelnost dělá referraly. Nízkonákladový plán: LinkedIn post ke každému dokončenému projektu (P1–P3 = tři posty s GIFem a jedním číslem — „recall@5 0.68→0.87 and what it took"); lokální meetupy (Vídeň i Praha mají živé AI/ML/Python scény — jedno „ahoj, dělám přechod z dat do AI engineeringu, tohle jsem postavila" osobně vydá za dvacet aplikací); a odpovídání na technické dotazy v komunitách nástrojů, které používáš (LangChain/Qdrant/Langfuse Discord/GitHub) — nejrychlejší cesta, jak být vidět pro lidi, kteří nabírají.

## ✅ ÚKOLY K DÍLU 16
- [ ] **16.1 CLAUDE.md pro cvičné repo i P1–P3:** konvence, vrstvy, knihovny, zákazy. *DoD:* asistent po něm generuje kód konzistentní s tvým stylem (ověř na jednom úkolu before/after).
- [ ] **16.2 Odpověď na „how do you use AI coding tools":** napiš a nacvič 60s odpověď postavenou na 16.1 (dělba práce → spec-first → review rituál → železné pravidlo). *DoD:* nahraná, poslechnutá, zkrácená.
- [ ] **16.3 Informační dieta:** vyber 3 týdenní zdroje + nastav čtvrtletní připomínku „10 inzerátů vs checklist". *DoD:* zapsáno v decisions.md; první průchod hotový.
- [ ] **16.4 První viditelnost:** LinkedIn post o dokončeném Dílu/projektu s jedním číslem a jedním grafem. *DoD:* publikováno. (Ano, je to nepříjemné. Ano, funguje to.)

## 🎤 Interview check — Díl 16
1. How do you use AI coding assistants, and where do you draw the line? (dělba práce + železné pravidlo)
2. A new RAG technique is trending this week — walk me through how you'd decide whether to adopt it. (filtr + golden set za odpoledne)
3. How do you keep a codebase consistent when part of it is AI-generated? (CLAUDE.md, review rituál, CI brány z D7–8)

---

# PŘÍLOHA A — ZDROJE A REFERENCE

*Kurátorovaný minimální seznam — ne všechno, co existuje, ale to, k čemu se budeš vracet. Vždy preferuj oficiální dokumentaci před tutoriály: nástroje z této knihy se mění rychle a docs jsou jediný zdroj, který se mění s nimi.*

**Dokumentace nástrojů (tvoje denní záložky):** Python docs (asyncio, typing) · Pydantic v2 · FastAPI · uv & ruff (docs.astral.sh) · pytest · httpx · tenacity · OpenAI API reference · Anthropic docs (zvlášť sekce o tool use a prompt cachingu) · sentence-transformers · pgvector README · Qdrant docs · LangGraph docs · MCP specifikace (modelcontextprotocol.io) · Ragas · DeepEval · Langfuse · Docker docs · GitHub Actions docs · Azure Container Apps / Azure OpenAI docs · Streamlit docs.

**Koncepční čtení s dlouhou trvanlivostí:** Anthropic „Building Effective Agents" (taxonomie z D5.1) · Anthropic „Contextual Retrieval" (D4.3) · OWASP Top 10 for LLM Applications (D8.5) · MTEB leaderboard (D3.1) · „Lost in the Middle" (paper za D2.3) · dokumentace dbt (pro P1 korpus).

**Knihy (volitelné prohloubení):** *AI Engineering* (Chip Huyen) — nejbližší knižní protějšek této učebnice, dobrá na druhé čtení oboru jinýma očima; *Designing Machine Learning Systems* (táž autorka) — jen vybrané kapitoly o evaluaci a datech; libovolná moderní kniha o FastAPI, pokud chceš backend do větší hloubky.

**Praxe a komunita:** GitHub repa nástrojů (issues jsou učebnice provozních problémů) · Discord/fóra Langfuse, Qdrant, LangChain · lokální meetupy (Vídeň/Praha: PyData, ML/AI meetupy) · mock interview platformy dle chuti.

**Trh práce (ulož si hledání + alerty):** LinkedIn Jobs (AT + CZ + EU remote) · karriere.at · devjobs.at · StepStone.at · jobs.cz · startupjobs.cz · weworkremotely / RemoteOK pro EU-remote filtr.

---

# ZÁVĚREČNÉ SLOVO KE KOMPLETNÍ KNIZE

Šestnáct dílů, jedna nit: **pojem → kód → úkol s DoD → projekt → číslo → příběh na pohovor.** Kniha je navržená tak, aby po jejím projití neexistovala otázka typické Applied AI Engineer smyčky, na kterou bys neměla odpověď podloženou vlastním repem — a to je definice „ready", se kterou jsme začínaly.

Poslední rada je stejná jako u Ironmana: plán je papír, závod se vyhrává konzistentními tréninky. Otevři Díl 0, založ repo a odškrtni první checkbox ještě dnes.

---
