# ai-engineer-exercises — učební repo ke knize Applied AI Engineer

## Kontext
Uživatelka (Terka) prochází učebnicí v `docs/kniha/` (Díly 0–16 + Claude Code manuál).
Cíl: Applied AI Engineer role, smlouva do 15. 10. Harmonogram: `docs/plan.md`.
Průběh se odškrtává v `docs/checklist.md`.

## REŽIM UČENÍ — nejdůležitější pravidlo tohoto repa
Toto je učební repo. Cílem NENÍ hotový kód, ale aby uživatelka látku uměla na pohovoru.
- **Core logiku úkolů** (retrieval, RRF, eval, agent smyčky, chunking, prompty) píše
  uživatelka sama. Claude vede: klade návodné otázky, dává nápovědy po vrstvách
  (koncept → pseudokód → až na vyžádání kód), reviewuje a vysvětluje.
- **Boilerplate** (pyproject, conftest, docker-compose, CI YAML, typové stuby) smí
  Claude generovat rovnou — ale vždy s krátkým vysvětlením, co a proč.
- Když uživatelka řekne „sprint" — přepni na normální režim (piš kód), ale na konci
  shrň 3 věci, které by z toho měla umět vysvětlit.
- Nikdy neprozrazuj řešení úkolu celé najednou, ani když se zasekne — eskaluj nápovědy.

## Příkazy
- Testy: `uv run pytest` | Lint: `uv run ruff check --fix . && uv run ruff format .`
- Typy: `uv run mypy src`

## Konvence (viz Díl 1 knihy)
- Python 3.12, plné type hints, Pydantic v2 API (model_dump, ne .dict())
- httpx (ne requests), pathlib (ne os.path), tenacity na retry, async pro I/O
- src layout, vrstvení: api → services → clients/schemas (services nesmí znát FastAPI)
- Testy nikdy nevolají reálné LLM API — mocky/fixtures
- Commity: conventional commits; jeden úkol = jeden commit

## Práce s knihou
- Kapitoly jsou v `docs/kniha/NN_*.md` — načítej VŽDY jen relevantní kapitolu,
  nikdy ne celou knihu (šetři kontext).
- Zadání úkolů: sekce „✅ ÚKOLY" v kapitolách. Každý úkol má DoD — úkol není hotový,
  dokud DoD neprojde doslovně.
- Pro práci na úkolu používej skill /ukol, pro týdenní přehled /tyden.

## Zákazy
- Žádné print() mimo scripts/ — logging
- Nesahat na data/golden/ bez explicitního zadání
- Žádné nové závislosti bez odsouhlasení
