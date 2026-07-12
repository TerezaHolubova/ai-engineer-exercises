# CC-4 — HOOKS: DETERMINISTICKÉ ŘÍZENÍ

## 4.1 Co je hook

Hook = akce navěšená na událost životního cyklu Claude Code. Na rozdíl od všeho ostatního v tomto manuálu se **spustí vždy** — žádný úsudek modelu. Registruješ je v `settings.json` (`.claude/settings.json` = projektový, sdílený gitem; `~/.claude/settings.json` = osobní globální), případně přímo ve frontmatteru skillu/subagenta.

Typy hooků: **command** (shell skript — nejčastější), **prompt** (jednorázové LLM posouzení), **agent** (multi-turn subagent s nástroji — nejmocnější a nejdražší), plus HTTP a mcp_tool pro integrace.

Hlavní události (kompletní seznam v docs):

| Událost | Kdy | Typické použití |
|---|---|---|
| **PreToolUse** | před spuštěním nástroje; **umí blokovat** | bezpečnostní checkpoint č. 1 |
| PostToolUse | po nástroji | auto-format po editaci, log |
| UserPromptSubmit | po odeslání promptu; umí blokovat/doplnit | validace, injektáž kontextu |
| PermissionRequest | Claude žádá o povolení | auto-approve/deny podle politiky |
| **Stop / SubagentStop** | Claude „dohotovil"; umí vrátit k práci | kontrola úplnosti, quality gate |
| SessionStart / SessionEnd | start/konec session | načtení kontextu (git status), úklid |
| PreCompact | před kompakcí okna | záloha transkriptu |

Mechanika command hooků: skript dostane **JSON na stdin** (událost, nástroj, argumenty). Rozhoduje **exit kód**: `0` = pokračuj (stdout se může přidat do kontextu), `2` = **blokuj a stderr pošli Claudovi jako chybu k nápravě** (⟵ tohle je ta tvrdá záruka a zároveň self-correction smyčka), jiný = nefatální varování. `"async": true` pro pomalé úlohy (lint velkého repa) — neblokuje práci, výsledek dorazí v dalším tahu. V cestách používej `$CLAUDE_PROJECT_DIR`.

## 4.2 Startovní sada hooků (celá jde do `.claude/settings.json` v P1/P2)

**Hook 1 — bezpečnostní zámek na Bash (PreToolUse):**

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command",
                    "command": "$CLAUDE_PROJECT_DIR/.claude/hooks/guard_bash.py" }]
      }
    ]
  }
}
```

```python
#!/usr/bin/env python3
"""guard_bash.py — blokuje nebezpečné příkazy a sahání na tajemství/ground truth."""
import json, re, sys

payload = json.load(sys.stdin)
cmd = payload.get("tool_input", {}).get("command", "")

BLOCK = [
    (r"\brm\s+-rf\s+(/|~|\.)($|\s)", "rm -rf na root/home/cwd je zakázán"),
    (r"\bgit\s+push\s+.*--force", "force push je zakázán — použij PR"),
    (r"(cat|less|grep|cp|mv)\s+.*\.env\b", ".env obsahuje tajemství — nesahat"),
    (r"data/golden/.*\.jsonl", "golden dataset je ground truth — změny jen ručně"),
    (r"\bdocker\s+system\s+prune", "prune maže i cizí věci — ručně"),
]
for pattern, reason in BLOCK:
    if re.search(pattern, cmd):
        print(f"BLOCKED: {reason}. Příkaz: {cmd}", file=sys.stderr)
        sys.exit(2)          # blokuj + vysvětlení jde Claudovi, ať se opraví
sys.exit(0)
```

**Hook 2 — auto-format po každé editaci (PostToolUse):**

```json
"PostToolUse": [
  { "matcher": "Edit|Write",
    "hooks": [{ "type": "command", "async": true, "timeout": 60,
                "command": "cd $CLAUDE_PROJECT_DIR && uv run ruff check --fix . && uv run ruff format ." }] }
]
```

Pointa: formátování zmizí z CLAUDE.md (prosba), z code review (hádka) i z tvé hlavy — prostě se **děje**. Přesně rozdíl mezi „policy" a „mechanism".

**Hook 3 — quality gate na Stop (prompt hook):**

```json
"Stop": [
  { "hooks": [{ "type": "prompt",
      "prompt": "Zkontroluj, zda byly splněny VŠECHNY požadavky ze zadání této session, včetně testů a aktualizace dokumentace. Pokud něco chybí, vyjmenuj to a pokračuj v práci." }] }
]
```

Léčí nejčastější zlozvyk agentů: prohlásit hotovo v 80 %. (Stop hook s exit 2 / prompt verdiktem vrací Clauda k práci.)

**Hook 4 — kontext při startu session (SessionStart):**

```json
"SessionStart": [
  { "hooks": [{ "type": "command",
      "command": "cd $CLAUDE_PROJECT_DIR && echo '== git status ==' && git status -sb && echo '== poslední eval ==' && tail -5 reports/latest.md 2>/dev/null" }] }
]
```

Každá session začíná s přehledem stavu repa a poslední eval hodnoty — nula úsilí, trvalý efekt.

## ⚠️ Časté chyby
- Bezpečnostní pravidla v CLAUDE.md místo v PreToolUse hooku (probabilistické vs deterministické — viz CC-0).
- Sync hook na pomalou úlohu → session „zamrzá"; použij `async`.
- Hook, který loguje tajemství (payload obsahuje argumenty nástrojů!) — hookové logy jsou taky logy, platí Díl 8.5.
- Zapomenuté `chmod +x` na skriptu hooku (klasika prvních pěti minut).

## ✅ Úkoly CC-4
- [ ] **CC-4.1:** Nasaď guard_bash.py; otestuj, že `rm -rf` i čtení `.env` jsou blokované a Claude dostane vysvětlení. *DoD: screenshot blokace do NOTES.md; hook v gitu P1 i P2.*
- [ ] **CC-4.2:** Nasaď auto-format hook. *DoD: schválně špatně odsazený edit se sám opraví; ruff hlášky přestaly chodit do PR.*
- [ ] **CC-4.3:** Nasaď Stop quality gate. *DoD: na úkolu se 3 požadavky (kód+test+README) Claude bez připomenutí dodá všechny tři; zdokumentuj případ, kdy ho hook vrátil.*
- [ ] **CC-4.4 (interview zlato):** Změř před/po: 10 úkolů bez hooků vs s hooky — kolikrát jsi musela ručně zasahovat. *DoD: číslo do NOTES.md; hotová odpověď na „how do you make AI coding reliable?".*

---

# CC-5 — SUBAGENTS: IZOLOVANÍ SPECIALISTÉ

## 5.1 Kdy subagent (a kdy ne)

Subagent = markdown soubor v `.claude/agents/` (projektový) nebo `~/.claude/agents/` (osobní): YAML frontmatter + **tělo, které je jeho system promptem** (nejčastější omyl: není to user prompt!). Běží ve **vlastním kontextovém okně** s vlastními nástroji a oprávněními; do hlavní session vrací jen výsledek.

Dva důvody použití: (1) **ochrana hlavního okna** — research, čtení logů, prohledávání kódu vyprodukuje tisíce řádek balastu, který už nikdy nepoužiješ; subagent ho stráví u sebe a vrátí odstavec; (2) **specializace a omezení** — reviewer s read-only nástroji nemůže „opravovat" věci, které má jen posoudit. Kdy NE: když chceš postup vidět a řídit krok po kroku (→ skill, běží v hlavním okně) a pro triviální úlohy (režie spawnutí + ztráta sdíleného kontextu). Vyvolání: Claude deleguje sám podle description, nebo explicitně `@nazev-agenta`. Vytvoření: napiš soubor ručně, nebo o něj Clauda požádej.

## 5.2 Tři subagenti, kteří se ti zaplatí

**`code-reviewer` — přísný recenzent (read-only!):**

```markdown
---
name: code-reviewer
description: Přísné code review po napsání nebo změně kódu. Použij proaktivně
  po dokončení implementace, před /pr-prep, nebo na vyžádání "zreviduj".
tools: Read, Grep, Glob, Bash(uv run pytest*), Bash(uv run mypy*)
model: sonnet
---
Jsi senior Python reviewer. Hodnotíš proti konvencím v CLAUDE.md a proti:
typová úplnost, error handling (žádné holé excepty, retry na síti), async
korektnost (žádné blokující volání v async), testovatelnost, bezpečnost
(tajemství, injection), vrstvení api→services→clients.

Výstup: nálezy seřazené podle závažnosti (CRITICAL/WARN/NIT), každý s cestou,
řádkem a návrhem opravy. Žádná chvála, žádné parafráze kódu. Pokud je vše
v pořádku, řekni to jednou větou. NIKDY kód sám neopravuj — jen posuzuj.
```

Všimni si: `tools` bez Write/Edit = reviewer **nemůže** zasahovat (least privilege, zase). A `model:` per agent — levný model na mechanické úlohy, silný na review.

**`docs-scout` — rešeršník, který nezaplevelí okno:**

```markdown
---
name: docs-scout
description: Vyhledá aktuální dokumentaci/API referenci knihovny a vrátí
  stručný výtah s příklady. Použij při nejistotě ohledně API (Ragas, LangGraph,
  Langfuse, Qdrant...) místo hádání z paměti.
tools: WebSearch, WebFetch, Read
model: haiku
---
Najdi OFICIÁLNÍ dokumentaci (docs.* domény, GitHub README), ne blogy.
Vrať: (1) přesnou signaturu/použití s minimálním příkladem, (2) verzi, ke
které se vztahuje, (3) odkaz. Max 30 řádek. Pokud si nejsi jistý, řekni to.
```

Řeší zastaralé API v trénovacích datech — přesný problém „Pydantic v1 vs v2" z učebnice, systémově.

**`golden-guard` — doménový specialista na eval data:**

```markdown
---
name: golden-guard
description: Kontrola kvality golden datasetu po jeho změnách - schéma,
  duplicity, vyváženost kategorií, kontaminace (otázky prosáklé do promptů).
tools: Read, Grep, Bash(uv run python*)
model: haiku
---
Zvaliduj data/golden/*.jsonl: Pydantic schéma (schemas/eval.py), duplicitní
otázky (normalizovaný text), poměr kategorií (ruční/syntetické/bez odpovědi
dle README), a grep zda se žádná golden otázka nevyskytuje v src/ promptech
(kontaminace!). Výstup: PASS/FAIL per kontrola + detail selhání.
```

Paralelismus zdarma: „@docs-scout zjisti aktuální Ragas API a @code-reviewer mezitím zreviduj retrieval/" — běží souběžně, každý ve svém okně.

## ⚠️ Časté chyby
- Tělo psané jako úkol („zreviduj tento kód") místo jako system prompt („jsi reviewer, který…").
- Vágní description → Claude agenta nikdy nedeleguje; platí totéž co u skills (CC-3.2).
- Subagent na všechno → ztrácíš sdílený kontext a platíš režii; hlavní session je pořád default.

## ✅ Úkoly CC-5
- [ ] **CC-5.1:** Nasaď code-reviewer; nech ho projít hotový úkol z učebnice. *DoD: aspoň 3 nálezy zpracované (opraveno / zdůvodněně zamítnuto v NOTES.md) — rovnou máš materiál k úkolu 1.6.*
- [ ] **CC-5.2:** Nasaď docs-scout; použij při implementaci Ragas evalu (T4–T5), kde se API reálně hýbe. *DoD: jeden případ, kdy scout vyvrátil zastaralé API z paměti — zapiš.*
- [ ] **CC-5.3:** Nasaď golden-guard + naväž na workflow `/golden-add` skillu. *DoD: schválně vložená duplicita je chycena.*

---

# CC-6 — MCP V CLAUDE CODE: PŘIPOJENÍ SVĚTA

Claude Code je MCP **host** (Díl 5.6 učebnice) — servery mu přidávají nástroje. Konfigurace v `.mcp.json` v rootu projektu (sdílené gitem) nebo přes `claude mcp add`:

```json
{
  "mcpServers": {
    "analytics": {
      "command": "uv",
      "args": ["run", "python", "-m", "aagent.mcp_server.server"]
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": { "GITHUB_TOKEN": "${GITHUB_TOKEN}" }
    }
  }
}
```

Tvoje tři use-cases v pořadí hodnoty: (1) **vlastní server z P2** — Claude Code se ptá tvé databáze tvými bezpečnými SQL tools (a máš demo „vlastní MCP v denním použití", což je na pohovoru vzácnost); (2) **GitHub server** — issues a PR bez opouštění terminálu; (3) **Langfuse/observability** — „najdi trace včerejšího pomalého dotazu a diagnostikuj" (existuje-li server, jinak stačí tvůj vlastní tenký přes FastMCP — hodina práce s Dílem 5.6).

Bezpečnostní rámec z učebnice platí beze změny: server = závislost s přístupem k datům; least privilege, tool výstupy = nedůvěryhodná data (nepřímá injection), instaluj jen důvěryhodné. `/mcp` ukáže stav připojených serverů.

- [ ] **CC-6.1:** Připoj MCP server z P2 do Claude Code a polož 5 analytických dotazů. *DoD: screenshot do README P2 (milník M5 splněn mimochodem).*

---

# CC-7 — HEADLESS REŽIM A CI: CLAUDE BEZ TERMINÁLU

`claude -p "prompt"` = neinteraktivní běh (výstup na stdout, `--output-format json` pro stroje). Tím se Claude Code stává **skriptovatelnou komponentou**:

```bash
# Jednorázové dávky
claude -p "Přelož všechny docstringy v src/datadocs/ingest/ do angličtiny, zachovej formát" \
  --allowedTools "Read,Edit"

# Quality gate v CI (GitHub Actions krok) — automatické review PR
- name: AI review
  run: |
    claude -p "Zreviduj diff tohoto PR proti konvencím v CLAUDE.md. \
    Výstup: markdown s nálezy CRITICAL/WARN. Žádné opravy." \
    --output-format text > review.md
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
```

(Pro GitHub review existuje i hotová integrace `/install-github-app`, resp. `/code-review`; headless varianta ti dává plnou kontrolu nad promptem a je přenositelná — na Pro plánu ověř aktuální dostupnost v docs.) Pravidla pro CI: **explicitní `--allowedTools`** (žádný interaktivní souhlas tam není!), rozumný limit, výstup jako artefakt/PR komentář — nikdy ne auto-merge. Claude v CI je další „LLM v produkci": platí observabilita a cost control z Dílu 8.

- [ ] **CC-7.1:** Přidej AI review krok do CI P1 (non-blocking, komentář do PR). *DoD: review komentář na reálném PR; jedna zachycená chyba.*

---

# CC-8 — PLAYBOOK: JAK TO CELÉ SLOŽIT (A KDY CO NEPOUŽÍT)

## 8.1 Vývoj setupu po vrstvách (nedělej všechno v týdnu 1!)

- **T1–T2:** CLAUDE.md + návyky z CC-1 (plan mode, verify). Nic víc.
- **T3–T4:** guard_bash + auto-format hooky; první skill `/eval-run`, jakmile existuje eval.
- **T5–T7:** `/pr-prep`, code-reviewer subagent, Stop quality gate.
- **T8–T10:** MCP z P2, docs-scout, golden-guard, CI review.
- Každou vrstvu přidávej, **až když pocítíš bolest, kterou řeší** — setup pro setup je prokrastinace v hezkém převleku.

## 8.2 Anti-patterny (pojmenuj je na pohovoru, action je v ceně)

1. **Vibe-coding bez specifikace** — generovat, „vypadá to dobře", commit. Léčba: plan mode + DoD + testy.
2. **Nekonečná session** — 4 hodiny, plné okno, zmatené odpovědi. Léčba: jeden úkol = jedna session; `/compact` vědomě.
3. **CLAUDE.md jako román** — 300 řádek, které model přestane vážit. Léčba: 50 řádek + skills + hooks.
4. **Důvěra bez verifikace** — hooks a review subagent snižují riziko, ale poslední podpis je tvůj. Nástroj škáluje tvoje standardy — pokud žádné nemáš, škáluje jejich absenci.
5. **Setup-hraní místo práce** — viz 8.1.

## 8.3 60vteřinová interview odpověď (nauč se, uprav si)

*"I treat Claude Code as a programmable junior engineer, not a chat window. Deterministic layers enforce my standards: hooks physically block dangerous commands and secret access, auto-format after every edit, and a stop-gate checks the task is actually complete. Probabilistic layers encode my workflows: a CLAUDE.md with project conventions, skills for repeatable procedures like running our RAG evaluation and interpreting it against thresholds, and subagents — a read-only code reviewer and a docs scout that verifies current library APIs instead of trusting training data. I plan before executing, review every diff, and nothing I can't explain gets committed. The result is speed without losing ownership — and the same discipline I apply to production agents applied to my own tooling."*

## 8.4 Master checklist manuálu

- [ ] CC-1: /init, plan mode návyk, /rewind vyzkoušen
- [ ] CC-2: CLAUDE.md ve všech aktivních repech (≤ 50 řádek, týdenní údržba)
- [ ] CC-3: skills /eval-run, /pr-prep (+ /golden-add, /redteam později)
- [ ] CC-4: hooky guard_bash, auto-format, Stop gate, SessionStart kontext
- [ ] CC-5: subagenti code-reviewer, docs-scout, golden-guard
- [ ] CC-6: vlastní MCP server z P2 připojen
- [ ] CC-7: AI review v CI (non-blocking)
- [ ] CC-8: 60s interview odpověď nahraná a odposlechnutá

## 🎤 Interview check — celý manuál

1. How do you use AI coding assistants day to day? (odpověď 8.3)
2. What's the difference between putting a rule in CLAUDE.md versus a hook? (deterministic vs probabilistic — s příkladem rm -rf)
3. When do you reach for a subagent instead of a skill? (izolace okna + specializace vs viditelný řízený postup)
4. How do you keep AI-generated code trustworthy? (plan mode, testy jako DoD, read-only reviewer, hooks, železné pravidlo)
5. How would you use an AI coding tool safely in CI? (explicit allowedTools, non-blocking review, žádný auto-merge, cost control)

---

*Konec manuálu. Slovo závěrem: všechno v něm je aplikace učebnice na tebe samotnou — descriptions jsou prompty (D2), hooks jsou guardrails (D8), subagenti jsou multi-agent patterns (D5), MCP je D5.6 a celý setup je „production concerns" tvého vlastního vývoje. Až ho budeš stavět, uvědom si, že si tím zároveň procvičuješ látku na pohovor — dvakrát vytěžený čas.*
