# DÍL 5 — AGENTI A MCP

*Cíl dílu: rozumět tomu, co agent skutečně je (a kdy je špatná volba), umět postavit produkčně ukázněného agenta v LangGraph a napsat vlastní MCP server. Agentní systémy jsou ~30 % take-home úkolů a nejrychleji rostoucí požadavek inzerátů; MCP se objevuje i v českých inzerátech doslovně.*

## 5.1 Co je agent — bez marketingu

Definice, se kterou obstojíš na pohovoru: **agent = LLM, který v cyklu rozhoduje o dalším kroku a používá nástroje, dokud nesplní cíl.**

```
CHAIN (workflow):   krok A → krok B → krok C          # cestu určil programátor
AGENT:              ┌─→ Think → Act (tool) → Observe ─┐   # cestu určuje model za běhu
                    └─────────────←────────────────────┘
```

Tool calling smyčku z Dílu 2.7 už jsi napsala — to **byl** primitivní agent. Rozdíl proti produkčnímu agentovi je v ukázněnosti: explicitní stav, limity, error handling, observabilita, testovatelnost.

### Kdy agent, kdy chain — rozhodovací rámec (interview klasika)

**Chain (fixní workflow), když:** kroky jsou předem známé a stejné pro každý vstup („naparsuj fakturu → zvaliduj → ulož"), potřebuješ predikovatelnost, latenci, nízkou cenu, snadný debugging. **Většina produkčních LLM úloh jsou chainy** — a je to správně.

**Agent, když:** cesta k cíli závisí na průběžných výsledcích (data exploration: „podle toho, co vrátí první dotaz, se rozhodnu, kam dál"), počet a pořadí kroků nelze určit předem, úloha vyžaduje kombinování nástrojů ad-hoc.

**Cena agentnosti:** nedeterminismus (dva běhy ≠ stejný výsledek), násobná latence a cena (N LLM volání), nové failure módy (zacyklení, runaway tool calls, „retrieval drift" — agent se prohledá k irelevanci), těžší testování. Odpověď *„I'd start with a workflow and only add agency where the eval shows it's needed"* je seniorní odpověď.

Užitečné mezistupně (Anthropic taxonomie „building effective agents" — přečti si originál, je krátký): prompt chaining, **routing** (klasifikátor pošle vstup do specializované větve), **parallelization**, **orchestrator-workers**, **evaluator-optimizer** (generátor + kritik ve smyčce). Většina „agentů" v produkci jsou ve skutečnosti tyhle vzory — a je to dobře.

## 5.2 LangGraph — ukázněný agent

LangGraph modeluje aplikaci jako **stavový graf**: uzly (funkce měnící stav) + hrany (řízení toku, i podmíněné + cykly). Proti holé smyčce získáš: explicitní, typovaný stav; checkpointing (persistence stavu → obnova, time-travel debugging, human-in-the-loop pauzy); vizualizaci grafu; streaming průběhu.

```python
# uv add langgraph langchain-anthropic
from typing import Annotated, TypedDict
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AnyMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

# 1) STAV — typovaný, explicitní; add_messages = reducer, který appenduje
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    steps: int

# 2) TOOLS — description je prompt! (pravidla z Dílu 2.7 platí beze zbytku)
@tool
def run_sql(query: str) -> str:
    """Execute a read-only SQL SELECT against the analytics DB and return rows as JSON.
    Use for any question about orders, customers, revenue. Only SELECT is allowed."""
    return execute_readonly(query)          # sandbox viz 5.3!

@tool
def get_schema(table: str) -> str:
    """Return column names and types for a table. Call before writing SQL for it."""
    return describe_table(table)

tools = [run_sql, get_schema]
llm = ChatAnthropic(model="claude-haiku-4-5").bind_tools(tools)

# 3) UZLY
def agent_node(state: AgentState) -> dict:
    resp = llm.invoke([SYSTEM_MSG, *state["messages"]])
    return {"messages": [resp], "steps": state["steps"] + 1}

def should_continue(state: AgentState) -> str:
    if state["steps"] >= 8:                      # tvrdý limit kroků — VŽDY
        return "end"
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else "end"

# 4) GRAF
g = StateGraph(AgentState)
g.add_node("agent", agent_node)
g.add_node("tools", ToolNode(tools))             # spustí tool cally, vrátí ToolMessages
g.add_edge(START, "agent")
g.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
g.add_edge("tools", "agent")                     # ← cyklus: výsledky zpět agentovi
app = g.compile()

result = app.invoke({"messages": [("user", "Kolik objednávek jsme měli v Q1 podle regionů?")],
                     "steps": 0})
```

Poznámky k produkci:
- **Checkpointing:** `g.compile(checkpointer=MemorySaver())` (dev) / Postgres checkpointer (prod) + `config={"configurable": {"thread_id": ...}}` → konverzace přežije restart; a umožní **human-in-the-loop**: `interrupt_before=["tools"]` zastaví graf před vykonáním nástroje a čeká na schválení — standardní vzor pro destruktivní akce.
- **Streaming průběhu:** `app.astream(..., stream_mode="updates")` → UI může ukazovat „volám get_schema…" živě.
- `create_react_agent` (prebuilt) ti celý tenhle graf složí na jeden řádek — dobré na prototyp; ruční graf ti dává limity, custom uzly (validace, sumarizace stavu) a je to ten, který chceš ukázat v portfoliu.
- LangGraph není jediná volba (PydanticAI — typová elegance; CrewAI — role-based multi-agent; OpenAI Agents SDK), ale je nejžádanější v inzerátech — uč se primárně ten.

## 5.3 Bezpečné nástroje — tvůj SQL příklad

Agent je jen tak bezpečný jako jeho nástroje. U `run_sql` (jádro portfolio Projektu 2):

```python
import sqlglot                     # uv add sqlglot — SQL parser (znáš syntax stromy z DWH!)
from sqlglot import exp

ALLOWED = (exp.Select,)

def validate_sql(query: str) -> str:
    tree = sqlglot.parse_one(query, read="postgres")
    if not isinstance(tree, ALLOWED):
        raise ValueError("Only SELECT statements are allowed.")
    for node in tree.walk():
        if isinstance(node, (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, exp.Create)):
            raise ValueError("Write operations are not allowed.")
    return tree.limit(500).sql(dialect="postgres")   # vynuť LIMIT

def execute_readonly(query: str) -> str:
    safe = validate_sql(query)
    # + DB uživatel s POUZE SELECT granty (obrana do hloubky, ne jen parser!)
    # + statement_timeout na spojení (např. 5 s)
    ...
```

Vrstvy obrany: (1) parser-level validace, (2) **read-only DB role** — i kdyby parser selhal, DB zápis odmítne, (3) timeout + row limit, (4) logování každého dotazu, (5) u citlivých akcí human-in-the-loop. Tuhle pětici odrecituj na pohovoru, kdykoli padne „text-to-SQL" — je to rozdíl mezi hračkou a nasaditelným systémem.

## 5.4 Paměť agentů

- **Krátkodobá** = messages ve stavu grafu. Roste každým krokem → u dlouhých běhů **trimming** (posledních N zpráv) nebo **sumarizace** (uzel, který starou historii shrne do jedné system zprávy — checkpointing to pak persistuje).
- **Dlouhodobá** = cokoli mimo běh: uživatelské preference v DB, epizodická paměť ve vektorovém store („co jsme spolu řešili minule" → retrieval = RAG nad vlastní historií). Nepřeháněj: pro 90 % aplikací stačí krátkodobá + pár řádků profilu uživatele.

## 5.5 Multi-agent systémy — střízlivě

Vzory: **supervisor** (router deleguje na specialisty), **pipeline** (výstup agenta A je vstup B), **debata/kritik** (generátor + reviewer). Kdy má multi-agent smysl: skutečně oddělené domény nástrojů/kontextu (SQL analytik vs. web researcher), nebo kontext jednoho agenta neúnosně roste. Kdy ne: „zní to cool". Každý další agent násobí nedeterminismus a cenu; koordinace agentů je open problém. Prakticky: supervisor pattern v LangGraph = graf, jehož uzly jsou (sub)grafy — architektonicky nic nového, jen dražší. Na pohovoru boduje střízlivost, ne nadšení.

## 5.6 MCP — Model Context Protocol

### Co to je a proč vzniklo

MCP je otevřený standard (původně Anthropic, dnes pod Linux Foundation / Agentic AI Foundation; adoptovaný OpenAI, Googlem, Microsoftem) pro připojování AI aplikací k nástrojům a datům. Řeší **N×M problém**: místo custom integrace každý-nástroj-s-každou-aplikací napíšeš **jeden MCP server** a použije ho Claude Desktop, Claude Code, IDE, tvůj vlastní agent — cokoliv s MCP klientem. „USB-C pro AI."

### Architektura

- **Host** — AI aplikace (Claude Code, IDE, tvůj agent).
- **Client** — komponenta hostu, drží 1:1 spojení se serverem.
- **Server** — vystavuje capabilities. Tři primitiva:
  - **tools** — funkce, které smí model volat (write/execute sémantika),
  - **resources** — data ke čtení adresovaná URI (read sémantika; např. `schema://tables/orders`),
  - **prompts** — pojmenované šablony promptů pro uživatele.
- **Transport:** `stdio` (server = lokální subprocess; dev default) nebo **streamable HTTP** (vzdálený server; produkce, autentizace).

### Vlastní MCP server — FastMCP

```python
# uv add "mcp[cli]"
# server.py — MCP server nad tvou analytickou DB
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("analytics")

@mcp.tool()
def run_sql(query: str) -> str:
    """Execute a read-only SQL SELECT against the analytics DB.
    Returns rows as JSON. Only SELECT allowed; results capped at 500 rows."""
    return execute_readonly(query)           # stejná bezpečná vrstva z 5.3!

@mcp.tool()
def list_tables() -> str:
    """List all tables available in the analytics DB with row counts."""
    ...

@mcp.resource("schema://{table}")
def table_schema(table: str) -> str:
    """Column names, types and descriptions for the given table."""
    ...

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

Registrace v Claude Code (`.mcp.json` v projektu):

```json
{
  "mcpServers": {
    "analytics": {
      "command": "uv",
      "args": ["run", "python", "server.py"]
    }
  }
}
```

…a Claude Code najednou umí odpovídat na dotazy nad tvou DB tvými nástroji. Tohle je pro tebe strategický moment: **tentýž bezpečný SQL tool slouží (a) tvému LangGraph agentovi napřímo, (b) komukoli přes MCP.** Jedna investice, dvě rozhraní — přesně tak je postavený portfolio Projekt 2.

### MCP bezpečnost (ptají se!)

MCP server = kód s přístupem k datům, spouštěný s důvěrou hosta. Rizika: **tool poisoning** (zlovolný server s manipulativními descriptions), **prompt injection přes tool results** (data z nástroje obsahují instrukce), únik přihlašovacích údajů, absence jemného access controlu ve standardu samotném. Zásady: instaluj jen důvěryhodné servery (jako závislosti!), least-privilege přístupy (read-only role), loguj tool cally, k výsledkům nástrojů přistupuj jako k nedůvěryhodným datům (Díl 8).

## 5.7 Evaluace agentů

Těžší než RAG eval — nehodnotíš jen finální odpověď, ale **trajektorii**:
- **Task success rate:** sada úloh se známým výsledkem („kolik objednávek v Q1?" → ověřitelné číslo) → % splněných. Základ; udrž si golden set úloh jako v Dílu 4.
- **Tool correctness:** volal správné nástroje se správnými argumenty? (DeepEval `ToolCorrectnessMetric`, nebo vlastní assert na trajektorii z checkpointu.)
- **Efektivita:** kroky/tokeny/cena na úlohu — agent, který úlohu splní za 14 kroků místo 3, je bug s dobrým koncem.
- **Robustnost:** schválně rozbité vstupy (neexistující tabulka, nejednoznačný dotaz) → zotaví se? zeptá se? nebo halucinuje?

## ✅ ÚKOLY K DÍLU 5

### Úkol 5.1 — Chain vs agent na vlastní kůži
**Postup:** úlohu „odpověz na analytickou otázku nad SQLite databází" (vezmi veřejný dataset, např. Chinook) vyřeš dvakrát: (a) fixní chain: NL→SQL→spusť→shrň; (b) LangGraph agent s get_schema+run_sql. Na 10 otázkách (5 jednoduchých, 5 multi-hop) porovnej úspěšnost, kroky, tokeny, latenci.
**DoD:** tabulka chain vs agent; závěr, pro které otázky agent stojí za vícenáklady. (Tohle porovnání je hotová interview odpověď na „when agents?".)

### Úkol 5.2 — Produkční LangGraph agent
**Postup:** rozšiř agenta z 5.1: typovaný stav, step limit, sqlglot validace + read-only role + timeout (5.3), chyby toolů zpět modelu, checkpointing (MemorySaver), streaming průběhu do CLI (typer + rich).
**DoD:** agent přežije: nevalidní SQL (opraví se), neexistující tabulku (zeptá se/nahlásí), pokus o UPDATE (odmítne), 20 nesmyslných dotazů bez zacyklení; vše vidět v logu.

### Úkol 5.3 — Vlastní MCP server
**Postup:** zabal nástroje z 5.2 do FastMCP serveru (tools: run_sql, list_tables; resource: schema://{table}); zaregistruj do Claude Code; polož skrz něj 5 dotazů.
**DoD:** Claude Code úspěšně používá tvůj server (screenshot/log do repa); README s instalací serveru; bezpečnostní sekce popisující vrstvy obrany.

### Úkol 5.4 — Agent eval harness
**Postup:** golden set 15 úloh s ověřitelnými výsledky (JSONL); runner spustí agenta nad každou (async, semafor), vyhodnotí správnost výsledku (přesná shoda čísla/množiny) + tool correctness + kroky/cenu; report do `reports/agent_eval.md`.
**DoD:** success rate ≥ 80 % na jednoduchých úlohách; report s rozborem selhání; jeden fix promptu/description doložený before/after.

## 🎤 Interview check — Díl 5

1. When is an agentic architecture the wrong solution? What do you use instead?
2. Walk me through your LangGraph agent: state, nodes, edges, and where the loop can go wrong.
3. How do you make a text-to-SQL tool safe? (pět vrstev z 5.3)
4. What is MCP, what problem does it solve, and what are its three server primitives?
5. How do you evaluate an agent beyond "the final answer looks right"?
6. How do you stop an agent from looping forever or burning budget?
7. What are the security risks of running third-party MCP servers?

---
