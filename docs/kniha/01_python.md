# DÍL 1 — PYTHON NA ÚROVNI SOFTWARE ENGINEERA

*Tento díl je nejdůležitější v celé knize. Všechno ostatní — RAG, agenti, produkce — stojí na Pythonu psaném jako software, ne jako skript. Tvoje mezera není v logice (tu máš z 10 let analytiky), ale v disciplíně a vzorech, které používají inženýrské týmy.*

## 1.1 Proč „analytický Python" nestačí

Analytický Python vypadá takhle:

```python
import pandas as pd
df = pd.read_csv("data.csv")
df = df[df["status"] == "active"]
result = df.groupby("region")["revenue"].sum()
print(result)
```

Funguje, splní úkol, ale: nemá typy, nemá testy, nemá error handling, neběží paralelně, nedá se importovat, nedá se nasadit. Inženýrský Python řeší stejný problém takto:

```python
from pathlib import Path
import pandas as pd

def load_active_revenue_by_region(csv_path: Path) -> "pd.Series[float]":
    """Načte CSV a vrátí součet revenue aktivních zákazníků podle regionu.

    Raises:
        FileNotFoundError: pokud soubor neexistuje.
        KeyError: pokud chybí očekávané sloupce.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Vstupní soubor nenalezen: {csv_path}")
    df = pd.read_csv(csv_path)
    required = {"status", "region", "revenue"}
    if missing := required - set(df.columns):
        raise KeyError(f"Chybějící sloupce: {missing}")
    active = df.loc[df["status"] == "active"]
    return active.groupby("region")["revenue"].sum()
```

Rozdíly, které recruiter uvidí za 30 sekund: typové anotace, docstring s dokumentovanými výjimkami, validace vstupu, `pathlib` místo stringových cest, walrus operátor pro čitelnou kontrolu, funkce místo skriptu (testovatelná, importovatelná). Tenhle díl tě naučí psát druhou verzi automaticky.

## 1.2 Type hints — typování jako architektura

### Proč typy

Python je dynamicky typovaný, ale moderní produkční Python je **staticky anotovaný**. Tři důvody:

1. **Chyby se najdou před spuštěním.** `mypy` (nebo rychlejší `pyright`) zkontroluje typovou konzistenci celého projektu za sekundy. V LLM aplikacích, kde jeden request stojí peníze, je to zásadní.
2. **Typy jsou dokumentace, která nelže.** Docstring může zastarat; anotace `def embed(texts: list[str]) -> list[list[float]]` je kontrakt vynucovaný nástrojem.
3. **IDE a AI asistenti fungují násobně lépe.** Pylance i Claude Code generují přesnější kód, když znají typy.

### Základní syntax (Python 3.12+)

```python
# Primitivy a kolekce — od 3.9+ se používají malá písmena, ne typing.List
def chunk_text(text: str, size: int = 512, overlap: int = 64) -> list[str]: ...

# Optional — moderní zápis přes | (od 3.10), ne typing.Optional
def find_user(user_id: int) -> User | None: ...

# Slovníky a vnořené struktury
def parse_scores(raw: dict[str, list[float]]) -> dict[str, float]: ...

# Union více typů
def load_config(source: str | Path | dict) -> Config: ...

# Callable — funkce jako parametr (běžné u retry logiky, hooků)
from collections.abc import Callable
def with_retry(fn: Callable[[str], str], attempts: int = 3) -> Callable[[str], str]: ...

# TypeAlias pro čitelnost složitých typů
type Embedding = list[float]           # Python 3.12 syntax
type SearchResult = tuple[str, float]  # (chunk_text, score)

def search(query: Embedding, top_k: int) -> list[SearchResult]: ...
```

### Pokročilejší vzory, které v AI kódu potkáš denně

```python
from typing import Literal, TypedDict, Protocol, Any
from collections.abc import Iterator, AsyncIterator

# Literal — omezená množina hodnot; skvělé pro role zpráv a názvy modelů
Role = Literal["system", "user", "assistant", "tool"]

class Message(TypedDict):
    role: Role
    content: str

# Protocol — strukturální typování ("duck typing s kontrolou").
# Definuješ rozhraní bez dědičnosti — klíčové pro výměnu LLM providerů:
class LLMClient(Protocol):
    def complete(self, messages: list[Message], temperature: float = 0.0) -> str: ...

def summarize(client: LLMClient, text: str) -> str:
    """Funguje s OpenAI, Anthropic i mock klientem — cokoli, co má .complete()."""
    return client.complete([{"role": "user", "content": f"Summarize: {text}"}])

# Generátory — typ pro streaming tokenů
def stream_tokens(prompt: str) -> Iterator[str]: ...
async def astream_tokens(prompt: str) -> AsyncIterator[str]: ...
```

**Best practice knihovny a nástroje:**
- **mypy** — standard pro typovou kontrolu; konfiguruj v `pyproject.toml`, začni s `strict = false` a postupně zpřísňuj.
- **pyright/Pylance** — rychlejší alternativa, běží ti v VS Code automaticky.
- Vyhýbej se `Any` — je to typová „díra". Když nevíš typ, použij `object` a zužuj přes `isinstance`, nebo si typ dodefinuj.

```toml
# pyproject.toml — rozumný startovní mypy config
[tool.mypy]
python_version = "3.12"
warn_return_any = true
warn_unused_ignores = true
disallow_untyped_defs = true   # každá funkce musí mít anotace
ignore_missing_imports = true  # knihovny bez stubs nepadají
```

### ⚠️ Časté chyby

- `def f(items: list = [])` — **mutable default argument**, klasická past: default se sdílí mezi voláními. Správně: `items: list | None = None` a uvnitř `items = items or []`.
- Anotovat všechno jako `dict` — místo toho `TypedDict` nebo rovnou Pydantic model (viz 1.3).
- Ignorovat mypy chyby přes plošné `# type: ignore` — každé ignore musí mít kód chyby: `# type: ignore[arg-type]`.

## 1.3 Pydantic v2 — páteř každé AI aplikace

Pydantic je nejdůležitější knihovna celé knihy. Uvidíš ji: (a) ve FastAPI pro validaci requestů, (b) ve structured outputs z LLM, (c) v konfiguraci aplikace, (d) v definicích tools pro agenty. Verze 2 má validační jádro v Rustu (pydantic-core) a je řádově rychlejší než v1.

### Základy

```python
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

class DocumentChunk(BaseModel):
    """Jeden chunk dokumentu připravený k embeddingu."""
    id: str
    text: str = Field(min_length=1, max_length=8000)
    source: str
    page: int | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, str] = Field(default_factory=dict)

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()

# Vytvoření s validací — špatná data = okamžitá, čitelná chyba
chunk = DocumentChunk(id="c1", text="  Obsah...  ", source="manual.pdf", page=3)
chunk.text            # "Obsah..." — validator ořezal mezery

# Serializace (API odpovědi, ukládání)
chunk.model_dump()          # dict
chunk.model_dump_json()     # JSON string

# Deserializace (parsování LLM výstupu, API requestu)
data = '{"id": "c2", "text": "...", "source": "faq.md"}'
chunk2 = DocumentChunk.model_validate_json(data)   # vyhodí ValidationError při nevalidním vstupu
```

**Klíčové API v2 (pozor na zastaralé v1 návody!):**

| Pydantic v1 (zastaralé) | Pydantic v2 (používej) |
|---|---|
| `.dict()` | `.model_dump()` |
| `.json()` | `.model_dump_json()` |
| `.parse_obj()` / `.parse_raw()` | `.model_validate()` / `.model_validate_json()` |
| `@validator` | `@field_validator` |
| `class Config:` | `model_config = ConfigDict(...)` |

### Proč je Pydantic zásadní pro LLM: kontrakt mezi pravděpodobnostním modelem a deterministickým kódem

LLM vrací text. Tvůj kód potřebuje data. Pydantic je most:

```python
from pydantic import BaseModel

class TicketClassification(BaseModel):
    category: Literal["billing", "technical", "account", "other"]
    priority: Literal["low", "medium", "high", "urgent"]
    summary: str = Field(max_length=200)
    requires_human: bool

# Schéma modelu pošleš LLM (detailně v Dílu 2):
schema = TicketClassification.model_json_schema()
# ...a odpověď validuješ:
result = TicketClassification.model_validate_json(llm_response)
```

Když LLM vrátí `"priority": "CRITICAL"` (které není v Literal), Pydantic vyhodí `ValidationError` s přesným popisem — a ty můžeš chybu poslat modelu zpět k opravě (retry pattern, Díl 2.7). Bez validace by ti nevalidní hodnota tiše protekla do databáze.

### pydantic-settings — konfigurace aplikace

Nikdy nečti env proměnné roztroušeně přes `os.getenv()` po celém kódu. Best practice je jedna typovaná konfigurační třída:

```python
# src/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str                    # povinné — appka bez něj nenastartuje (fail fast!)
    anthropic_api_key: str | None = None   # volitelné
    llm_model: str = "gpt-4o-mini"
    max_tokens: int = 1024
    environment: Literal["dev", "staging", "prod"] = "dev"

settings = Settings()  # načte .env + env proměnné, zvaliduje, spadne při chybě
```

`uv add pydantic-settings`. Výhoda: aplikace spadne **při startu** s jasnou chybou „openai_api_key: field required", ne za hodinu v produkci uprostřed requestu.

### ⚠️ Časté chyby

- Míchání v1 a v2 API podle starých tutoriálů — vždy zkontroluj, že návod je pro v2.
- Používání `dict` tam, kde měl být model: `def process(data: dict)` říká čtenáři nic; `def process(data: TicketClassification)` říká všechno.
- Validace „někdy později" — validuj na hranicích systému (API vstup, LLM výstup, načtení souboru), uvnitř už pracuj s validovanými objekty.

## 1.4 Struktura projektu — src layout

Analytici píší ploché skripty; inženýři strukturují balíčky. Standard 2026 je **src layout**:

```
muj-projekt/
├── pyproject.toml          # metadata, závislosti, konfigurace nástrojů (VŠE v jednom)
├── uv.lock                 # zamčené verze závislostí (commituj!)
├── .env                    # tajemství (NEcommituj)
├── .gitignore
├── README.md
├── src/
│   └── muj_projekt/
│       ├── __init__.py
│       ├── core/
│       │   ├── config.py       # pydantic-settings
│       │   └── logging.py      # setup logování
│       ├── schemas/            # Pydantic modely (datové kontrakty)
│       │   └── documents.py
│       ├── services/           # byznys logika (čisté funkce/třídy, bez FastAPI)
│       │   ├── chunking.py
│       │   └── retrieval.py
│       ├── clients/            # obálky externích API (OpenAI, Qdrant...)
│       │   └── llm.py
│       └── api/                # FastAPI vrstva (od Dílu 6)
│           └── routes.py
└── tests/
    ├── conftest.py             # sdílené fixtures
    ├── test_chunking.py
    └── test_retrieval.py
```

**Proč src layout:** zabraňuje náhodným importům z pracovního adresáře (testuješ nainstalovaný balíček, ne lokální soubory), vynucuje čisté oddělení kódu a testů. `uv init --lib` ti tuhle strukturu založí.

**Vrstvení (dependency rule):** `api` → `services` → `clients`/`schemas`. Nikdy naopak. Services nesmí vědět o FastAPI — díky tomu je otestuješ bez HTTP a znovupoužiješ v CLI, agentu i notebooku.

## 1.5 uv — správa prostředí a závislostí

`uv` (od Astral, autorů ruff) je v roce 2026 standard. Nahrazuje pip, venv, pip-tools, pipx i pyenv, a je 10–100× rychlejší.

```bash
uv init --lib                  # nový projekt se src layoutem
uv add httpx pydantic          # přidá závislost do pyproject.toml + nainstaluje
uv add --dev pytest ruff mypy  # dev závislosti (netáhnou se do produkce)
uv remove httpx                # odebrání
uv sync                        # nainstaluje přesně podle uv.lock (CI, nový stroj)
uv run pytest                  # spustí příkaz uvnitř projektového venv
uv run python -m muj_projekt   # není potřeba aktivovat venv!
uv lock --upgrade              # aktualizace zamčených verzí
uv python install 3.12         # správa verzí Pythonu
```

**Best practices:**
- `uv.lock` **vždy commituj** — garantuje identické prostředí u tebe, v CI i v Dockeru.
- Rozlišuj runtime závislosti (`uv add`) a dev závislosti (`uv add --dev`). Do produkčního Docker image jdou jen runtime.
- Verze Pythonu připni v `pyproject.toml`: `requires-python = ">=3.12"`.

## 1.6 Ruff — lint a formátování v jednom

Ruff nahradil flake8, isort, black i pylint. Jeden nástroj, konfigurace v `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = [
    "E", "W",   # pycodestyle
    "F",        # pyflakes (nepoužité importy, proměnné)
    "I",        # isort (řazení importů)
    "B",        # bugbear (reálné bugy: mutable defaults!)
    "UP",       # pyupgrade (modernizace syntaxe)
    "SIM",      # zjednodušení kódu
    "PTH",      # vynucuje pathlib místo os.path
]

[tool.ruff.format]
quote-style = "double"
```

```bash
uv run ruff check --fix .   # lint + automatické opravy
uv run ruff format .        # formátování (drop-in náhrada black)
```

A **pre-commit**, aby nekvalitní kód nešel ani commitnout:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.4
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.13.0
    hooks:
      - id: mypy
        additional_dependencies: [pydantic]
```

```bash
uv add --dev pre-commit && uv run pre-commit install
```

## 1.7 Chyby a výjimky — error handling pro API svět

LLM aplikace žijí ze sítě: API padají, časují out, rate-limitují. Error handling není kosmetika, je to jádro spolehlivosti.

### Zásady

```python
# 1. Chytej KONKRÉTNÍ výjimky, nikdy holé `except:`
import httpx

try:
    response = client.post(url, json=payload, timeout=30.0)
    response.raise_for_status()
except httpx.TimeoutException:
    logger.warning("LLM request timeout, zkusím fallback model")
    ...
except httpx.HTTPStatusError as e:
    if e.response.status_code == 429:   # rate limit → retry s backoff
        ...
    elif e.response.status_code >= 500: # chyba serveru → retry
        ...
    else:                               # 4xx = chyba na naší straně → NErertryovat
        raise

# 2. Definuj vlastní výjimky pro doménu — volající pak nechytá httpx detaily
class LLMError(Exception):
    """Základní výjimka LLM vrstvy."""

class LLMRateLimitError(LLMError): ...
class LLMInvalidResponseError(LLMError):
    def __init__(self, raw_response: str, reason: str):
        self.raw_response = raw_response
        super().__init__(f"Nevalidní odpověď modelu: {reason}")

# 3. Fail fast na hranicích, toleruj uvnitř s rozmyslem
#    Konfigurace/vstupy: spadni hned a hlasitě.
#    Runtime volání LLM: retry, fallback, degradace — ale VŽDY zalogované.
```

### tenacity — retry s exponenciálním backoffem

Nepiš retry smyčky ručně; standard je knihovna **tenacity**:

```python
# uv add tenacity
from tenacity import (
    retry, stop_after_attempt, wait_exponential, retry_if_exception_type,
)

@retry(
    retry=retry_if_exception_type((httpx.TimeoutException, LLMRateLimitError)),
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=1, min=1, max=30),  # 1s, 2s, 4s... max 30s
    reraise=True,
)
def call_llm(messages: list[Message]) -> str:
    ...
```

**Proč exponenciální backoff:** při rate limitu okamžitý retry situaci zhoršuje. Zdvojnásobování čekání (ideálně s jitterem — tenacity: `wait_exponential_jitter`) dává službě čas se vzpamatovat. Tohle je oblíbená interview otázka: „Jak řešíš 429 z OpenAI API?"

## 1.8 Logging — ne print()

```python
# src/core/logging.py
import logging, sys

def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        stream=sys.stdout,   # kontejnery čtou stdout
    )

logger = logging.getLogger(__name__)   # v každém modulu

# Používej lazy formátování (parametry, ne f-string) a strukturované info:
logger.info("LLM call finished", extra={"model": model, "tokens": usage.total_tokens})
logger.warning("Retrieval returned %d chunks, expected >= %d", len(chunks), min_chunks)
logger.exception("LLM call failed")   # uvnitř except bloku — přidá traceback
```

**Best practices:** `logger.exception` v except blocích (automaticky loguje traceback); nikdy neloguj API klíče ani celé prompty s PII; pro produkci zvaž **structlog** (JSON logy — stroje je umí parsovat, v Dílu 8 na ně napojíme observabilitu). Print patří jen do jednorázových skriptů.

## 1.9 Async Python — proč a jak

### Proč async v AI aplikacích

Volání LLM trvá 1–30 sekund a 99 % toho času tvůj proces jen **čeká na síť**. Synchronní kód mezitím blokuje: server obsluhující 50 uživatelů by potřeboval 50 vláken. Async umožňuje jednomu vláknu obsluhovat tisíce čekajících operací — event loop mezi nimi přepíná v místech `await`.

Kdy async pomáhá: I/O-bound operace — HTTP volání (LLM API!), databáze, soubory, fronty. Kdy nepomáhá: CPU-bound výpočty (parsování velkého PDF, lokální embedding) — ty patří do `ProcessPoolExecutor` nebo synchronního workeru.

### Základy

```python
import asyncio
import httpx

async def fetch_completion(client: httpx.AsyncClient, prompt: str) -> str:
    """Jedno async volání — 'async def' + 'await' na I/O operacích."""
    resp = await client.post(API_URL, json={"prompt": prompt}, timeout=60.0)
    resp.raise_for_status()
    return resp.json()["text"]

async def main() -> None:
    prompts = ["Shrň dokument A", "Shrň dokument B", "Shrň dokument C"]
    async with httpx.AsyncClient() as client:            # jeden klient, sdílené spojení!
        # Paralelně — celkový čas ≈ nejpomalejší volání, ne součet:
        results = await asyncio.gather(
            *(fetch_completion(client, p) for p in prompts)
        )
    print(results)

asyncio.run(main())
```

### Vzory, které musíš znát

```python
# 1. gather s ošetřením chyb — jedna spadlá úloha nezabije ostatní
results = await asyncio.gather(*tasks, return_exceptions=True)
for r in results:
    if isinstance(r, Exception):
        logger.warning("Dílčí úloha selhala: %s", r)

# 2. Semaphore — omezení souběžnosti (rate limity providerů!)
sem = asyncio.Semaphore(5)   # max 5 souběžných LLM volání

async def bounded_call(prompt: str) -> str:
    async with sem:
        return await fetch_completion(client, prompt)

# 3. Timeout na úrovni úlohy
try:
    result = await asyncio.wait_for(fetch_completion(client, p), timeout=45.0)
except asyncio.TimeoutError:
    ...

# 4. TaskGroup (3.11+) — strukturovaná souběžnost, čistší než holé gather
async with asyncio.TaskGroup() as tg:
    t1 = tg.create_task(fetch_completion(client, "A"))
    t2 = tg.create_task(fetch_completion(client, "B"))
# po opuštění bloku jsou obě hotové (nebo vyletěla ExceptionGroup)
```

**Best practice knihovny:** **httpx** (async HTTP klient — sync i async stejné API, nahrazuje requests), **asyncio** ze stdlib, **anyio** (používá ho FastAPI pod kapotou). Oficiální SDK OpenAI (`AsyncOpenAI`) i Anthropic (`AsyncAnthropic`) jsou async-native.

### ⚠️ Časté chyby

- **Blokující volání v async funkci**: `time.sleep()`, `requests.get()` nebo těžké pandas operace uvnitř `async def` zablokují celý event loop (všechny uživatele!). Použij `await asyncio.sleep()`, `httpx.AsyncClient`, a CPU práci deleguj: `await asyncio.to_thread(cpu_heavy_fn, data)`.
- Zapomenuté `await` — `fetch_completion(...)` bez await vrátí coroutine objekt, nic se nespustí. Ruff/mypy to zachytí.
- Nový `httpx.AsyncClient()` pro každý request — klient drž jako singleton/dependency, jinak zahazuješ connection pool.

## 1.10 pytest — testování jako pracovní návyk

### Proč testovat AI aplikace

„LLM je nedeterministické, tak co testovat?" — Špatná úvaha. 80 % tvé aplikace je deterministická: chunking, parsování, retry logika, validace, skládání promptů. Ta se testuje klasicky. LLM část se **mockuje** v unit testech a **evaluuje** zvlášť (Díl 4/8).

### Základy

```python
# tests/test_chunking.py
import pytest
from muj_projekt.services.chunking import chunk_text

def test_chunk_respects_max_size():
    chunks = chunk_text("slovo " * 1000, size=100, overlap=20)
    assert all(len(c) <= 100 for c in chunks)

def test_chunks_overlap():
    chunks = chunk_text("abcdefghij" * 50, size=100, overlap=20)
    assert chunks[0][-20:] == chunks[1][:20]

def test_empty_input_returns_empty_list():
    assert chunk_text("") == []

@pytest.mark.parametrize("size,overlap", [(100, 100), (100, 150), (0, 0)])
def test_invalid_params_raise(size: int, overlap: int):
    with pytest.raises(ValueError):
        chunk_text("text", size=size, overlap=overlap)
```

```bash
uv run pytest -v                        # spustit vše
uv run pytest tests/test_chunking.py -k overlap   # filtr podle jména
uv run pytest --cov=src --cov-report=term-missing  # coverage (uv add --dev pytest-cov)
```

### Fixtures a mockování LLM

```python
# tests/conftest.py — sdílené fixtures pro celý testovací balík
import pytest
from unittest.mock import AsyncMock

@pytest.fixture
def mock_llm() -> AsyncMock:
    """Falešný LLM klient — testy neběhají proti API (rychlé, zdarma, deterministické)."""
    llm = AsyncMock()
    llm.complete.return_value = '{"category": "billing", "priority": "high"}'
    return llm

# tests/test_classifier.py
import pytest
from muj_projekt.services.classifier import classify_ticket

@pytest.mark.asyncio                       # uv add --dev pytest-asyncio
async def test_classify_parses_llm_json(mock_llm):
    result = await classify_ticket(mock_llm, "Nefunguje mi faktura")
    assert result.category == "billing"
    mock_llm.complete.assert_awaited_once()  # ověř, že se LLM volal právě jednou

@pytest.mark.asyncio
async def test_classify_retries_on_invalid_json(mock_llm):
    mock_llm.complete.side_effect = ["tohle není json", '{"category": "billing", "priority": "low"}']
    result = await classify_ticket(mock_llm, "...")
    assert result.priority == "low"
    assert mock_llm.complete.await_count == 2   # první selhal, druhý prošel
```

```toml
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"     # netřeba psát @pytest.mark.asyncio všude
testpaths = ["tests"]
```

**Best practices:** testuj chování, ne implementaci; jeden koncept na test; jména testů čti jako věty (`test_classify_retries_on_invalid_json`); happy path + edge cases + error path. Pro HTTP mockování používej **respx** (mockuje httpx na úrovni transportu) — realističtější než mockovat vlastní funkce.

## 1.11 Doprovodné dovednosti v rychlosti

- **pathlib** místo os.path: `Path("data") / "docs" / f"{name}.md"`, `.read_text()`, `.glob("*.pdf")`.
- **dataclasses vs Pydantic:** dataclass pro čistě interní objekty bez validace; Pydantic na hranicích (API, LLM, konfigurace, soubory).
- **Context managery:** `with open(...)`, `async with httpx.AsyncClient()`; vlastní přes `@contextlib.contextmanager` (např. časovač trvání operace).
- **Comprehensions & generátory:** `(embed(c) for c in chunks)` — lazy, paměťově šetrné pro velké korpusy.
- **f-strings s formátováním:** `f"{cost:.4f} USD"`, `f"{count=}"` (debug zápis).
- **match statement (3.10+):** čitelné větvení podle typu/struktury LLM odpovědí.

## ✅ ÚKOLY K DÍLU 1

Založ repo `ai-engineer-exercises`, projekt přes `uv init --lib`, zapni pre-commit. Všechny úkoly dělej v něm.

### Úkol 1.1 — Refaktoring analytického skriptu na typovaný modul
Vezmi libovolný svůj starší pandas skript (klidně ten CHANGEDATE/NaN comparison, co jsi řešila).
**Postup:** (1) rozděl na funkce s jednou odpovědností; (2) přidej type hints všude (pandas typy: `pd.DataFrame`, pro striktnost `uv add pandas-stubs`); (3) nahraď stringové cesty pathlib; (4) přidej validaci vstupů s vlastními výjimkami; (5) nahraď print za logging.
**Knihovny:** pandas, pathlib, logging.
**DoD:** `uv run mypy src` bez chyb, `uv run ruff check` bez chyb, skript funguje jako `python -m ...` i jako importovatelný modul.
**Proč:** přesně tenhle refaktoring je nejčastější „ukažte mi svůj kód" moment na screeningu.

### Úkol 1.2 — Pydantic modely pro doménu RAG
**Postup:** vytvoř `schemas/documents.py` s modely `Document`, `DocumentChunk`, `SearchQuery`, `SearchResult` (navrhni pole sama — minimálně id, text, source, score, metadata). Přidej field_validatory (neprázdný text, score v [0,1]) a `Settings` třídu přes pydantic-settings s `openai_api_key`.
**Knihovny:** pydantic, pydantic-settings.
**DoD:** `model_validate_json` na ručně napsaném vadném JSONu vyhodí ValidationError se srozumitelnou zprávou; testy na validní i nevalidní vstupy procházejí. Tyto modely použiješ v Dílech 3–4 beze změny.

### Úkol 1.3 — Async fan-out s limitem souběžnosti
**Postup:** napiš `services/fetcher.py` s funkcí `fetch_all(urls: list[str], max_concurrency: int = 5) -> list[FetchResult]`: (1) `httpx.AsyncClient` jako sdílený klient; (2) `asyncio.Semaphore` na limit; (3) `asyncio.gather(..., return_exceptions=True)`; (4) timeout 10 s per URL; (5) `FetchResult` je Pydantic model se `url`, `status`, `elapsed_ms`, `error: str | None`. Otestuj na 20 URL (např. httpbin.org/delay/1).
**Knihovny:** httpx, asyncio, pydantic.
**DoD:** 20 URL s delay 1 s doběhne za ~4 s (ne 20 s); jedna schválně rozbitá URL nepoloží běh; změř a zaloguj celkový čas.
**Proč:** tenhle vzor je 1:1 paralelní embedding tisíců chunků v Dílu 3.

### Úkol 1.4 — Retry dekorátor s tenacity
**Postup:** napiš klienta `clients/flaky.py`, který volá httpbin.org/status/500,200 (náhodné chyby), a obal ho tenacity retry: exponenciální backoff s jitterem, max 4 pokusy, retry jen na 5xx a timeout (na 4xx okamžitě vyhoď). Zaloguj každý pokus přes `before_sleep_log`.
**Knihovny:** tenacity, httpx, logging.
**DoD:** z logu je vidět rostoucí čekání mezi pokusy; test s respx ověří, že na 404 se neretryuje a na 500→200 se zotaví.

### Úkol 1.5 — Testovací kata
**Postup:** k úkolům 1.1–1.4 dopiš testy: min. 15 testů, z toho 4 async, 2 s parametrize, 2 používající mock/respx. Zapni coverage.
**Knihovny:** pytest, pytest-asyncio, pytest-cov, respx.
**DoD:** `uv run pytest --cov=src` ≥ 80 % coverage, vše zelené, běží i v čistém klonu repa přes `uv sync && uv run pytest`.

### Úkol 1.6 — Mini code review sebe sama
**Postup:** požádej Claude Code o review celého repa s promptem „review as a strict senior Python engineer; focus on typing, error handling, structure". Každý nález buď oprav, nebo do `NOTES.md` napiš, proč nesouhlasíš.
**DoD:** `NOTES.md` s ≥ 5 zpracovanými nálezy. Tenhle dokument je zlato pro behaviorální otázku „tell me about feedback you received on your code".

## 🎤 Interview check — Díl 1

Odpověz nahlas, anglicky, bez přípravy:
1. What does `async` actually buy you in an LLM application, and when would it NOT help?
2. Why is a mutable default argument dangerous in Python?
3. How do you handle a 429 from a model provider? Walk me through your retry strategy.
4. What's the difference between a dataclass and a Pydantic model, and where do you draw the line?
5. How do you test code that calls an LLM?
6. Why src layout? Why lock files?

---
