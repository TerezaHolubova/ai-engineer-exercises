# APPLIED AI ENGINEER — UČEBNICE
## Kompletní cesta z Data Analytics do produkčního AI inženýrství

*Psáno pro profil: 10 let v Data Analytics, silné SQL, Snowflake, Databricks, Azure DevOps, střední Python. Cíl: Applied AI Engineer (LLM aplikace, RAG, agenti, produkční nasazení) pro trhy Rakousko / ČR / remote-EU.*

---

# DÍL 0 — JAK TUTO KNIHU POUŽÍVAT

## 0.1 Struktura knihy

Kniha má 14 dílů rozdělených do čtyř bloků:

**Blok I — Základy řemesla (Díly 1–2):** Python na úrovni software engineera a LLM fundamentals. Bez tohoto se nedá stavět nic dalšího.

**Blok II — Core AI stack (Díly 3–5):** Embeddingy, vektorové vyhledávání, RAG, agenti, MCP. Tohle je jádro toho, co Applied AI Engineer denně dělá.

**Blok III — Produkce (Díly 6–10):** FastAPI, Docker, CI/CD, observabilita, evaluace, cost management, security, Azure deployment, just-enough ML. Tohle je to, co odlišuje kandidáty, kteří dostanou nabídku, od těch, kteří mají „hezká dema".

**Blok IV — Kariéra (Díly 11–13):** Tři portfolio projekty rozpracované do úrovně souborové struktury a kódu, kapitola o pohovorech (anglicky) a finální roadmapa s checklisty.

## 0.2 Jak číst

Každá kapitola má stejný rytmus:

1. **Teorie** — vysvětlení do hloubky, ne jen seznam pojmů. Cílem je, abys na pohovoru dokázala vysvětlit *proč*, ne jen *co*.
2. **Kód a best practices** — konkrétní knihovny, konkrétní funkce, konkrétní vzory. Vždy uvádím, *kterou* knihovnu použít a *proč zrovna tu* (a čemu se vyhnout).
3. **⚠️ Časté chyby** — co dělají začátečníci špatně a jak to poznají recruiteři v kódu.
4. **✅ Úkoly s Definition of Done** — každý úkol má rozepsaný postup, použité knihovny a jasné kritérium hotovosti. Úkoly na sebe navazují a jejich výstupy se později stanou součástí portfolio projektů — nic nepřijde nazmar.
5. **🎤 Interview check** — otázky, které si po kapitole musíš umět zodpovědět nahlas.

Doporučené tempo: 1 díl za 1–2 týdny při ~10 hodinách týdně. Nečti pasivně — každý kód přepiš a spusť. Rozdíl mezi „četla jsem o async" a „napsala jsem async klienta s retry logikou" je přesně ten rozdíl, který pozná technický interviewer za prvních deset minut.

## 0.3 Setup prostředí (udělej hned teď)

Než začneš Díl 1, připrav si prostředí. Tohle je zároveň tvůj první kontakt s moderním Python tooling stackem 2026:

```bash
# 1. Nainstaluj uv — moderní správce Python prostředí a balíčků
# (nahrazuje pip + venv + pyenv + pip-tools v jednom, napsaný v Rustu)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Ověř instalaci
uv --version

# 3. Vytvoř adresář pro cvičení z této knihy
mkdir -p ~/ai-engineer-kniha && cd ~/ai-engineer-kniha

# 4. Inicializuj projekt (vytvoří pyproject.toml)
uv init --python 3.12

# 5. Přidej základní závislosti pro Blok I
uv add openai anthropic pydantic httpx python-dotenv
uv add --dev pytest pytest-asyncio ruff mypy
```

Dále budeš potřebovat:

- **API klíče:** OpenAI (platform.openai.com) a/nebo Anthropic (console.anthropic.com). Počítej s rozpočtem ~5–20 USD měsíčně na cvičení — používej nejlevnější modely (gpt-4o-mini, claude-haiku), pro učení bohatě stačí.
- **VS Code** s rozšířeními: Python, Pylance, Ruff, Even Better TOML. Claude Code už používáš — výborně, budeme ho aktivně využívat, ale s pravidlem: **kód, který ti vygeneruje, musíš umět řádek po řádku vysvětlit.** Na pohovoru budeš bez něj.
- **Docker Desktop** (potřeba od Dílu 3 pro pgvector/Qdrant a od Dílu 7 pro kontejnerizaci).
- **GitHub účet** s nastaveným SSH klíčem — všechny úkoly commituj. Zelený contribution graf za 6 měsíců je sám o sobě signál.

```bash
# .env soubor v rootu projektu (NIKDY necommitovat!)
# echo ".env" >> .gitignore
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

## 0.4 Kdo je Applied AI Engineer — definice role

### Co role obnáší

Applied AI Engineer staví **produkty nad existujícími foundation modely**. Nestaví modely — používá je. Konkrétní náplň typického týdne:

- Návrh a ladění **RAG pipeline**: jak rozsekat dokumenty, jak je indexovat, jak vyhledávat, jak vyhodnotit kvalitu.
- **Integrace LLM do aplikací**: volání API, structured outputs, tool calling, streaming, error handling, fallbacky mezi providery.
- **Agentní workflow**: kdy nechat model rozhodovat o dalším kroku, jak mu dát nástroje, jak ho ohlídat.
- **Evaluace**: golden datasety, automatizované metriky, regresní testy promptů. Bez měření se nedá nic zlepšovat.
- **Produkční provoz**: latence, náklady na token, caching, rate limiting, observabilita, incidenty.
- **Komunikace se stakeholdery**: překlad mezi „co model umí" a „co byznys potřebuje" — tady se ti hodí 10 let zkušeností s prezentováním dat.

### Čím role NENÍ

- **Není to ML Engineer**: netrénuješ modely, neladíš hyperparametry, neřešíš GPU clustery a distribuované trénování.
- **Není to Data Scientist**: nestavíš predikční modely a experimenty, i když statistické myšlení se hodí při evaluacích.
- **Není to MLOps Engineer**: nespravuješ model registry, feature story a retraining pipeline. Přebíráš jen „lehkou" část: deploy kontejnerů, CI/CD, monitoring.

Praktické pravidlo z trhu: *pokud jsi za posledních 18 měsíců dodala LLM-powered funkci do produkce, jsi Applied AI Engineer.* Celá tato kniha směřuje k tomu, abys tuhle větu mohla říct pravdivě — portfolio projekty jsou navrženy tak, aby se produkci maximálně blížily.

## 0.5 Gap analýza — odkud vycházíš a kam jdeš

### Co už máš (a je to víc, než si myslíš)

| Dovednost | Úroveň | Jak se přenáší do AI engineeringu |
|---|---|---|
| SQL | Expert | Text-to-SQL agenti, hybrid search (BM25 je v jádru lexikální dotazování), metadata filtry ve vektorových DB, analytika nad eval výsledky |
| Snowflake / Databricks | Pokročilá | RAG nad enterprise daty, ingest pipeline, data quality (nejčastější důvod selhání RAG v praxi!), Databricks Vector Search |
| Datové pipeline (ETL) | Pokročilá | RAG ingest JE ETL: extract dokumentů, transform (chunking, čištění), load (embedding + index) |
| Azure DevOps | Pokročilá | CI/CD koncepty se přenáší 1:1 na GitHub Actions, deployment na Azure |
| Python | Střední | Základ je; chybí SW vrstva (viz níže) |
| Statistika / metriky | Pokročilá | Evaluace LLM systémů je aplikovaná statistika: precision/recall, baseline, statistická významnost rozdílu mezi prompty |
| Stakeholder komunikace | Expert | Vysvětlování limitů LLM, ROI, expectations management |

### Co ti chybí (a co tato kniha zaplní)

| Gap | Závažnost | Kde v knize |
|---|---|---|
| Python na SW úrovni: typing, async, testy, struktura projektu | 🔴 Kritická | Díl 1 |
| LLM API, prompting, structured outputs, tool calling | 🔴 Kritická | Díl 2 |
| Embeddingy, vektorové DB, hybrid search | 🔴 Kritická | Díl 3 |
| RAG včetně evaluace | 🔴 Kritická | Díl 4 |
| Agenti, LangGraph, MCP | 🟡 Vysoká | Díl 5 |
| FastAPI, Docker, CI/CD | 🔴 Kritická | Díly 6–7 |
| Observabilita, cost, security | 🟡 Vysoká | Díl 8 |
| Cloud deploy (Azure) | 🟡 Vysoká | Díl 9 |
| Just-enough ML | 🟢 Střední | Díl 10 |

### Sebehodnocení — vyplň teď a pak znovu po každém bloku

Ohodnoť se 0–5 (0 = nikdy jsem to nedělala, 3 = zvládnu s dokumentací, 5 = vysvětlím u tabule a napíšu zpaměti):

- [ ] Python: napíšu typovaný modul s async funkcemi a testy — cíl 4
- [ ] LLM: vysvětlím attention, temperature, context window — cíl 4
- [ ] LLM: vynutím validní JSON výstup s retry logikou — cíl 5
- [ ] Vektory: postavím hybrid search s rerankingem — cíl 4
- [ ] RAG: navrhnu a vyhodnotím RAG pipeline end-to-end — cíl 5
- [ ] Agenti: postavím LangGraph agenta s tools a limity — cíl 4
- [ ] MCP: napíšu vlastní MCP server — cíl 3
- [ ] Produkce: FastAPI + Docker + GitHub Actions od nuly — cíl 4
- [ ] Observabilita: trace + cost dashboard v Langfuse — cíl 4
- [ ] Azure: nasadím kontejner s tajemstvími v Key Vault — cíl 3

## 0.6 Pravidla hry na dalších ~270 stran

1. **Všechno commituj.** Každý úkol = commit s rozumnou zprávou. Repo `ai-engineer-exercises` bude tvůj deník učení.
2. **Nepiš kód do notebooků** (kromě rychlých experimentů). Trh explicitně penalizuje „notebook-only experience". Piš moduly, skripty, balíčky.
3. **Měř.** Každé „zlepšení" (jiný chunking, reranker, prompt) doprovoď číslem před/po. Tenhle návyk tě na pohovorech odliší víc než cokoliv jiného.
4. **Používej Claude Code jako pair programmera, ne jako autora.** Nech si vysvětlovat, generovat boilerplate, review — ale architektonická rozhodnutí dělej sama a piš si k nim poznámky (budou se hodit u behaviorálních otázek).
5. **Anglická terminologie zůstává anglicky.** Na pohovoru budeš mluvit anglicky; nemá smysl učit se „vnořování" místo „embedding".

---
