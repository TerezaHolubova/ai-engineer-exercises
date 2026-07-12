# CLAUDE CODE — MANUÁL PRO PROFESIONÁLNÍ POUŽITÍ
## Doplněk k učebnici Applied AI Engineer

*Cíl manuálu: přejít od „píšu Claudovi prompty v terminálu" k „mám naprogramované vývojové prostředí, které vynucuje moje standardy a šetří mi hodiny týdně". Stejný formát jako učebnice: teorie → příklady → ⚠️ chyby → ✅ úkoly s DoD → 🎤 interview check. Všechny příklady jsou stavěné pro tvoje projekty (P1 DataDocs, P2 Analytics Agent) a tvůj stack (uv, ruff, mypy, pytest, FastAPI). Bonus: ovládnutí Claude Code je samo o sobě interview téma — „how do you use AI coding tools" je dnes standardní otázka a tenhle manuál je tvoje odpověď.*

*Pozn.: Claude Code se vyvíjí rychle — detaily ověřuj v oficiální dokumentaci (docs.claude.com/en/docs/claude-code). Koncepty v tomto manuálu jsou stabilní, konkrétní syntax se může posouvat.*

---

# CC-0 — MENTÁLNÍ MODEL: SEDM VRSTEV ŘÍZENÍ

Claude Code jde řídit sedmi mechanismy: **CLAUDE.md, rules, skills, subagents, hooks, output styles a úprava system promptu**. Většina lidí zná jen první a pak se diví, že „Claude neposlouchá". Klíč k celému manuálu je jedno rozlišení:

**Deterministické vrstvy** (stane se VŽDY):
- **CLAUDE.md / rules** — načtou se do kontextu při startu každé session a zůstávají tam.
- **Hooks** — skripty/kontroly navěšené na události životního cyklu; spustí se pokaždé, bez výjimky, bez „úsudku modelu".

**Probabilistické vrstvy** (model se rozhoduje, KDY je použít):
- **Skills** — postupy a znalosti, které si Claude natáhne, když je uzná za relevantní (nebo je vyvoláš ručně přes `/nazev`).
- **Subagents** — izolovaní pomocníci s vlastním kontextovým oknem, kterým hlavní session deleguje úkoly.

Z toho plyne **první zlaté pravidlo**: *pravidla, která musí platit na 100 % (bezpečnost, formátování, zákaz commitování .env), patří do hooks; pravidla, kde stačí úsudek modelu, patří do CLAUDE.md/skills.* Instrukce „nikdy nespouštěj destruktivní příkazy" v CLAUDE.md model většinou poslechne; hook ho **fyzicky zablokuje** vždy. U bezpečnosti deterministické poráží pravděpodobnostní — přesně tatáž logika jako pět vrstev obrany u text-to-SQL v Dílu 5.3 učebnice. Není to náhoda: **Claude Code JE agent** (LLM + tools + smyčka) a všechno, co ses naučila o řízení agentů, tady platí o tobě jako o jeho operátorovi.

Druhé zlaté pravidlo se týká **ekonomiky kontextového okna**. Session má jedno okno; všechno v něm soupeří o pozornost modelu: CLAUDE.md, historie, výpisy souborů, výstupy příkazů. Dlouhá session = zahlcené okno = horší výsledky (lost in the middle — Díl 2.3!). Nástroje na hygienu okna: `/clear` (nová session), `/compact` (shrnutí historie), a hlavně **subagents** — špinavou práci (prohledávání kódu, čtení logů, research) delegují do vlastního okna a vrátí jen shrnutí.

Rychlá rozhodovací tabulka (vrať se k ní, kdykoli váháš):

| Chci… | Použij |
|---|---|
| aby Claude znal konvence projektu v každé session | CLAUDE.md |
| znovupoužitelný postup („spusť eval a interpretuj výsledky") | Skill |
| 100% záruku (blokovat příkaz, formátovat po editaci) | Hook |
| izolovanou špinavou práci (research, review, log analýza) | Subagent |
| připojit externí systém (DB, Langfuse, GitHub) | MCP server |
| sdílet celý setup mezi projekty/lidmi | Plugin (balíček skills+agents+hooks) |

---

# CC-1 — ZÁKLADY OVLÁDÁNÍ SESSION

## 1.1 Setup a první spuštění

```bash
# Instalace (vyžaduje Node.js 18+); alternativně nativní installer z docs
npm install -g @anthropic-ai/claude-code

cd ~/projects/datadocs-assistant
claude                 # start interaktivní session v adresáři projektu
/init                  # Claude proskenuje repo a vygeneruje první CLAUDE.md
```

Užitečné startovní příkazy: `claude --continue` (pokračuj v poslední session), `claude --resume` (výběr ze starších sessions), `claude -p "prompt"` (neinteraktivní režim — viz CC-7).

## 1.2 Denní ergonomie, která dělá rozdíl

- **`@cesta/k/souboru`** — vloží soubor do kontextu adresně (rychlejší a levnější než „najdi soubor X"). `@src/datadocs/retrieval/hybrid.py zrefaktoruj RRF podle konvencí`.
- **`!prikaz`** — spustí bash přímo (výstup jde do kontextu): `!uv run pytest -x` a hned „oprav ten failing test".
- **Plan mode** (přepínání `Shift+Tab`) — Claude nejdřív **navrhne plán a nesmí editovat**, dokud plán neschválíš. Používej na všechno netriviální; 2 minuty čtení plánu ušetří 20 minut vracení špatné implementace. Tohle je nejpodceňovanější feature celého nástroje.
- **Esc** — přeruš Clauda uprostřed práce (kdykoli vidíš, že jde špatným směrem — nečekej na konec); **Esc Esc** — vrať se v historii a přeformuluj dřívější zadání.
- **`/rewind`** — checkpoint systém: vrátí stav kódu a/nebo konverzace k dřívějšímu bodu. Záchranná brzda pro „posledních 20 minut byla slepá ulička".
- **`/compact`** — shrň historii (uvolní okno, zachová podstatné); **`/clear`** — čistý start. Hygiena: nový úkol = nová session; `/compact` když session musí pokračovat, ale okno je plné.
- **`/model`** — přepínání modelu (silnější na plánování/architekturu, rychlejší+levnější na mechanické editace); **`/cost`** — spotřeba session.
- **Permission módy:** default (ptá se na akce) → „auto-accept edits" (`Shift+Tab`) → `--dangerously-skip-permissions` jen v sandboxu/CI, nikdy na stroji s přístupem k produkci. Nastavení trvalých povolení patří do `settings.json` (CC-4).

## 1.3 Workflow vzory (návyky > funkce)

1. **Explore → Plan → Execute → Verify.** „Přečti si src/datadocs/retrieval/ a testy" → plan mode: „navrhni, jak přidat reranking krok" → schválit → implementace → `!uv run pytest && uv run ruff check` → review diffu. Nikdy nezačínej implementací.
2. **TDD smyčka:** „napiš failing testy pro chování X (bez implementace)" → zkontroluj testy sama (!) → „implementuj, ať testy projdou; testy neměň". Claude Code je v TDD vynikající, protože má jasné kritérium hotovosti — a ty přesně tenhle vzor znáš z DoD kultury učebnice.
3. **Jeden úkol = jedna session = jeden commit/PR.** Míchání úkolů v jedné session zanáší kontext a plodí „mimochodem jsem ti přepsal i…".
4. **Verifikace je tvoje.** Diff čteš vždy; `git add -p` místo `git add .`; nic, co neumíš vysvětlit, nejde do commitu (železné pravidlo z Dílu 16 učebnice).

## ✅ Úkoly CC-1
- [ ] **CC-1.1:** V repu cvičení spusť `/init`, vygenerovaný CLAUDE.md zrediguj (nech max 40 řádek podstatného). *DoD: CLAUDE.md v gitu.*
- [ ] **CC-1.2:** Jeden úkol z učebnice (např. 1.3 async fan-out) odbav kompletně vzorem Explore→Plan→Execute→Verify, s plan mode. *DoD: v NOTES.md 3 věty, co plán odhalil dřív, než by to odhalil kód.*
- [ ] **CC-1.3:** Vyzkoušej `/rewind` na schválně špatné cestě (nech Clauda něco rozbít, vrať se). *DoD: umíš to bez googlení.*

---

# CC-2 — CLAUDE.md A RULES: PAMĚŤ PROJEKTU

## 2.1 Jak se načítá

- `~/.claude/CLAUDE.md` — **osobní**, platí ve všech projektech (tvoje globální preference).
- `./CLAUDE.md` v rootu repa — **projektový**, sdílený přes git (týmové konvence).
- `CLAUDE.md` v podadresářích — přidávají kontext pro práci v dané části (např. `tests/CLAUDE.md` s pravidly pro testy). Nepřepisují, doplňují.
- Vše se načte při startu session a **zůstává v okně celou dobu** → drž to krátké. Každý řádek platíš v každém requestu celé session.

## 2.2 Co tam patří (a co ne)

**Patří:** příkazy (jak buildit, testovat, lintovat), struktura projektu, tvrdá technická rozhodnutí, konvence, zákazy s důvodem. **Nepatří:** dlouhé postupy (→ skills), obecné rady („piš čistý kód"), věci vynutitelné nástrojem (formátování řeší ruff + hook, ne prosba).

Vzorový `CLAUDE.md` pro P1 (uprav a používej reálně):

```markdown
# DataDocs Assistant — konvence

## Příkazy
- Testy: `uv run pytest` (musí projít před každým commitem)
- Lint+format: `uv run ruff check --fix . && uv run ruff format .`
- Typy: `uv run mypy src`
- Lokální stack: `docker compose up` (api + pgvector + langfuse)

## Architektura (vrstvení — NIKDY neporušovat)
api → services → clients/schemas. Services nesmí importovat FastAPI.
Struktura: src/datadocs/{core,schemas,ingest,retrieval,generation,clients,evaluation,api}

## Konvence
- Python 3.12, plné type hints, Pydantic v2 API (model_dump, ne .dict()!)
- httpx (ne requests), pathlib (ne os.path), tenacity na retry
- Async pro I/O; CPU práce přes asyncio.to_thread
- Testy: pytest, mock LLM přes fixtures v conftest.py — testy NIKDY nevolají reálné API
- Commity: conventional commits (feat:, fix:, perf:, docs:)

## Zákazy
- Žádné print() mimo scripts/ — logging
- Nikdy nesahat na data/golden/*.jsonl bez explicitního zadání (eval ground truth!)
- Žádné nové závislosti bez ptaní (uv add jen po odsouhlasení)
```

**Rules** (`.claude/rules/*.md`) jsou novější doplněk: modulární soubory pravidel, které se dají cílit na části kódu — prakticky „rozsekaný CLAUDE.md". Používej, až kdyby CLAUDE.md rostl přes ~60 řádek; do té doby stačí jeden soubor.

## 2.3 Údržba

Během práce přidávej pravidla větou „zapiš do CLAUDE.md, že…" (nebo klávesou `#` — memory shortcut). Jednou týdně (nedělní review z harmonogramu!) CLAUDE.md pročti: zastaralá pravidla ven, opakující se chyby Clauda dovnitř. CLAUDE.md, který se rok neměnil, je mrtvý dokument.

## ✅ Úkoly CC-2
- [ ] **CC-2.1:** Napiš CLAUDE.md pro repo cvičení + později zkopíruj a uprav pro P1/P2. *DoD: ≤ 50 řádek; test „vygeneruj mi službu X" produkuje kód ve správné vrstvě se správnými knihovnami napoprvé.*
- [ ] **CC-2.2:** Před/po experiment: stejný prompt („napiš klienta pro počasí API") v repu bez CLAUDE.md a s ním. *DoD: diff obou výsledků v NOTES.md — tohle je zároveň tvoje interview demo hodnoty kontextu.*

---

# CC-3 — SKILLS: ZNOVUPOUŽITELNÉ POSTUPY

## 3.1 Co je skill

Skill = adresář `.claude/skills/<nazev>/` se souborem `SKILL.md` (+ volitelné podpůrné soubory: šablony, skripty, reference). Dvě cesty vyvolání: **ručně** (`/nazev` v terminálu — skills pohltily i dřívější „slash commands") nebo **automaticky** — Claude si při startu session načte jen `name` + `description` všech skills, a když úloha odpovídá description, natáhne si celé tělo. Skill běží **ve stejném kontextovém okně** (na rozdíl od subagenta) — vidíš a řídíš každý krok.

Kdy skill: jakmile stejné instrukce vkládáš do třetí session, nebo když sekce CLAUDE.md přerostla z „faktu" v „vícekrokový postup". Fakta → CLAUDE.md; postupy → skills.

## 3.2 Anatomie + klíčové pravidlo description

```markdown
---
name: eval-run
description: Spustí RAG evaluaci nad golden datasetem a interpretuje výsledky.
  Použij při požadavku na eval, měření kvality RAG, porovnání před/po změně
  retrievalu nebo promptu, nebo když se mění cokoli v src/datadocs/retrieval/.
allowed-tools: Bash(uv run *), Read
---

# Eval workflow

## Postup
1. Ověř čisté git status (necommitnuté změny = zmatené výsledky) — pokud špinavé, upozorni a zeptej se.
2. Spusť: `uv run python -m datadocs eval --golden data/golden/golden_v1.jsonl --report reports/`
3. Načti reports/latest.md a porovnej s reports/baseline.md.
4. Interpretuj PODLE DIAGNOSTICKÉHO STROMU:
   - context_recall ↓ → problém retrievalu (chunking/hybrid/k)
   - context ok + faithfulness ↓ → problém generování (prompt/počet chunků)
   - vše ok + stížnosti → problém dat
5. Výstup: tabulka metrika | baseline | teď | delta + verdikt (regrese/zlepšení/šum) + doporučený další krok.
6. Při regresi > 0.05 na faithfulness: navrhni git bisect podezřelých commitů.

## Prahy
faithfulness ≥ 0.85, context_recall ≥ 0.80. Delta < 0.02 = šum (judge variance), nevyvozuj závěry.
```

**Description je targeting instrukce, ne popisek.** Vágní description („pomáhá s kvalitou") se buď nespustí nikdy, nebo pořád. Dobrá description jmenuje: činnosti, soubory/adresáře, situace („když se mění src/.../retrieval/"). Stejná disciplína jako tool descriptions v Dílu 2.7 učebnice — skills JSOU tools pro agenta jménem Claude Code.

`allowed-tools` omezuje, co skill smí — `Bash(uv run *)` povolí jen uv příkazy. Least privilege platí i tady.

## 3.3 Skills, které si postav (tvůj startovní balíček)

1. **`/eval-run`** — výše; nejcennější skill celého přechodu (spouštíš denně od T4).
2. **`/new-service`** — postup založení nového service modulu: kam soubor, Pydantic schémata, test skeleton, kde registrovat. Šablonu kódu přilož jako `template.py` vedle SKILL.md a odkaž na ni (progressive disclosure: SKILL.md krátký, detaily v souborech, které si Claude načte podle potřeby).
3. **`/pr-prep`** — před otevřením PR: pytest + ruff + mypy, self-review diffu proti CLAUDE.md konvencím, návrh conventional-commit zprávy a PR description se sekcemi Co/Proč/Jak testováno.
4. **`/redteam`** — spusť red-team sadu z úkolu 8.4 proti lokálnímu API a vyhodnoť tabulkou (napojení na učebnici Díl 8).
5. **`/golden-add`** — interaktivní přidání položky do golden datasetu: zvaliduj schéma, zkontroluj duplicitu, doplň metadata, připomeň re-run evalu.

## ⚠️ Časté chyby
- Skill jako skladiště vědomostí o ničem („best practices") — skill má být **spustitelný postup s krokem 1..N a výstupním formátem**.
- Description psaná pro člověka, ne pro model (chybí „kdy použít").
- Obří SKILL.md — podpůrné soubory existují právě proto (a přesně tak jsou stavěné oficiální Anthropic skills, které stojí za prostudování jako vzor).

## ✅ Úkoly CC-3
- [ ] **CC-3.1:** Implementuj `/eval-run` pro P1, jakmile existuje eval CLI (T4–T5). *DoD: „změnil jsem chunking, zkontroluj dopad" auto-vyvolá skill a vrátí tabulku s verdiktem.*
- [ ] **CC-3.2:** Implementuj `/pr-prep`. *DoD: použit na 3 reálných PR; zachytil aspoň jeden problém před pushnutím.*
- [ ] **CC-3.3:** Otestuj auto-invocation: 5 promptů, které by skill MĚLY spustit, 5 které NE; podle výsledků zpřesni description. *DoD: 9/10 správně — právě jsi evaluovala a iterovala prompt (Díl 4 v malém!).*

---
