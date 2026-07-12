# DÍL 6 — FASTAPI: Z MODULU JE SLUŽBA

*Cíl dílu: zabalit RAG/agenta z Dílů 4–5 do produkčního HTTP API — s validací, dependency injection, streamingem, error handlingem, autentizací a testy. FastAPI je v inzerátech nejčastěji jmenovaný backend framework pro AI služby; „Build and scale AI-backed applications using Python and FastAPI" je doslovná citace z vídeňského bankovního inzerátu.*

## 6.1 Proč FastAPI a jak funguje

FastAPI stojí na dvou nohách, které už znáš: **Starlette** (ASGI — asynchronní webový standard; proto FastAPI nativně umí async z Dílu 1.9) a **Pydantic** (validace — proto se tvoje modely z Dílu 1.3 stanou přímo API kontrakty). Bonusy zadarmo: automatická OpenAPI/Swagger dokumentace na `/docs`, serializace, dependency injection.

Mentální model: **route funkce je tenká slupka** — přijme validovaný vstup, zavolá service vrstvu (tvůj kód z Dílů 4–5, který o FastAPI neví!), vrátí validovaný výstup. Všechna logika žije v services — proto šla testovat bez HTTP a proto půjde znovupoužít v CLI, workeru i MCP serveru.

## 6.2 Kostra aplikace

```
src/muj_projekt/
├── api/
│   ├── main.py          # vytvoření app, lifespan, middleware, routery
│   ├── deps.py          # dependency injection (klienti, settings, auth)
│   ├── routes/
│   │   ├── health.py
│   │   ├── chat.py      # /v1/chat — RAG endpoint (sync + streaming)
│   │   └── documents.py # /v1/documents — ingest endpoint
│   └── errors.py        # exception handlery
├── services/            # beze změny z Dílů 4–5
└── schemas/             # Pydantic request/response modely
```

```python
# api/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI

from muj_projekt.api.routes import chat, documents, health
from muj_projekt.clients.llm import AnthropicChat
from muj_projekt.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP: vytvoř drahé objekty JEDNOU (klienti drží connection pool!)
    app.state.llm = AnthropicChat(model=settings.llm_model)
    app.state.db_pool = await create_pg_pool(settings.database_url)
    yield
    # SHUTDOWN: uklid po sobě (graceful shutdown — orchestrátor ti dá pár sekund)
    await app.state.db_pool.close()

app = FastAPI(title="DataDocs Assistant", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(chat.router, prefix="/v1")
app.include_router(documents.router, prefix="/v1")
```

`lifespan` je moderní náhrada za zastaralé `@app.on_event("startup")` — potkáš oboje, piš lifespan. Vzor „drahé objekty jednou při startu, ne per request" je přímé pokračování pravidla o `httpx.AsyncClient` z Dílu 1.

## 6.3 Endpointy: request → service → response

```python
# schemas/api.py — API kontrakt je Pydantic, dokumentace se generuje sama
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    stream: bool = False

class Citation(BaseModel):
    chunk_id: str
    source: str

class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    usage: dict[str, int]
    latency_ms: int

# api/routes/chat.py
import time
from fastapi import APIRouter, Depends
from muj_projekt.api.deps import get_rag_service
from muj_projekt.schemas.api import ChatRequest, ChatResponse
from muj_projekt.services.rag import RAGService

router = APIRouter(tags=["chat"])

@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, rag: RAGService = Depends(get_rag_service)) -> ChatResponse:
    t0 = time.perf_counter()
    result = await rag.answer(req.query, top_k=req.top_k)
    return ChatResponse(
        answer=result.answer,
        citations=[Citation(chunk_id=c.id, source=c.source) for c in result.chunks_used],
        usage=result.usage,
        latency_ms=int((time.perf_counter() - t0) * 1000),
    )
```

Co tu FastAPI dělá za tebe: JSON s `query` delším než 4000 znaků vůbec nedojde do tvé funkce (422 s přesným popisem chyby); `top_k=999` taky ne; odpověď se zvaliduje proti `ChatResponse` (nikdy neuteče pole navíc, např. interní debug data). Validace na hranicích — přesně pravidlo z Dílu 1.3, teď vynucené frameworkem.

## 6.4 Dependency injection — testovatelnost zadarmo

```python
# api/deps.py
from fastapi import Request
from muj_projekt.services.rag import RAGService

def get_rag_service(request: Request) -> RAGService:
    return RAGService(llm=request.app.state.llm, db=request.app.state.db_pool)
```

`Depends` řeší tři věci najednou: (1) sdílení drahých objektů, (2) vrstvení (auth závisí na settings, service na klientech…), (3) **testy**: `app.dependency_overrides[get_rag_service] = lambda: fake_rag` — celé API otestuješ s mockem bez jediného skutečného LLM volání. To je odpověď na interview otázku „how do you test an API that calls an LLM?".

## 6.5 Streaming přes SSE

Streaming z Dílu 2.8 teď napojíme na HTTP. Standard pro LLM aplikace je **SSE (Server-Sent Events)** — jednosměrný stream `data:` řádků přes obyčejné HTTP (WebSocket je obousměrný a pro „server → klient tokeny" zbytečně složitý; tohle zdůvodnění se na pohovorech ptají):

```python
import json
from fastapi.responses import StreamingResponse

@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, rag: RAGService = Depends(get_rag_service)):
    async def event_gen():
        try:
            async for token in rag.astream_answer(req.query, top_k=req.top_k):
                yield f"data: {json.dumps({'token': token}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception:
            logger.exception("stream failed")
            yield f"data: {json.dumps({'error': 'internal_error'})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
```

Podstatné detaily: chyby uvnitř streamu **nejde** vrátit jako HTTP 500 (hlavička už odešla) → posílej error event v datech; `X-Accel-Buffering: no` vypíná buffering v reverse proxy (jinak ti nginx tokeny hromadí a streaming „nefunguje" — klasický produkční debugging příběh); klient čte přes `httpx` `client.stream(...)` nebo v browseru `EventSource`/`fetch`.

## 6.6 Error handling na úrovni API

Vlastní výjimky z Dílu 1.7 přelož na HTTP odpovědi **na jednom místě**:

```python
# api/errors.py
from fastapi import Request
from fastapi.responses import JSONResponse
from muj_projekt.clients.llm import LLMRateLimitError, LLMInvalidResponseError

def register_error_handlers(app):
    @app.exception_handler(LLMRateLimitError)
    async def rate_limited(request: Request, exc: LLMRateLimitError):
        return JSONResponse(status_code=503, content={"error": "llm_overloaded",
                            "detail": "Model provider is rate limiting, try again shortly."},
                            headers={"Retry-After": "5"})

    @app.exception_handler(LLMInvalidResponseError)
    async def invalid_llm(request: Request, exc: LLMInvalidResponseError):
        logger.error("invalid llm output: %s", exc.raw_response[:500])
        return JSONResponse(status_code=502, content={"error": "llm_invalid_output"})
```

Zásady: klientovi **nikdy neposílej traceback ani prompt** (únik interních dat); stavové kódy vybírej vědomě (429 tvůj rate limit, 502/503 problém upstream LLM, 422 nevalidní vstup — nechá FastAPI); každá 5xx musí být v logu s kontextem (request id, viz Díl 8).

## 6.7 Autentizace API klíčem + rate limiting

Pro portfolio služby stačí API key v hlavičce; v enterprise ho nahradí OAuth/JWT, vzor zůstává:

```python
# api/deps.py
import secrets
from fastapi import Header, HTTPException

async def require_api_key(x_api_key: str = Header()) -> None:
    if not secrets.compare_digest(x_api_key, settings.api_key):   # constant-time!
        raise HTTPException(status_code=401, detail="Invalid API key")

# použití: router = APIRouter(dependencies=[Depends(require_api_key)])
```

Rate limiting knihovnou **slowapi** (`uv add slowapi`) — limity per klíč/IP (`@limiter.limit("20/minute")`). U LLM API limituj přísněji než u běžných API: každý request = reálné peníze; rate limit je tu i cost control (víc v Dílu 8).

## 6.8 Testování API

```python
# tests/test_api.py — uv add --dev httpx
import pytest
from httpx import ASGITransport, AsyncClient
from muj_projekt.api.main import app
from muj_projekt.api.deps import get_rag_service

@pytest.fixture
async def client(fake_rag):
    app.dependency_overrides[get_rag_service] = lambda: fake_rag
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        yield c
    app.dependency_overrides.clear()

async def test_chat_returns_citations(client):
    r = await client.post("/v1/chat", json={"query": "Jak vrátím zboží?"},
                          headers={"X-API-Key": "test"})
    assert r.status_code == 200
    assert r.json()["citations"]

async def test_validation_rejects_long_query(client):
    r = await client.post("/v1/chat", json={"query": "x" * 5000})
    assert r.status_code == 422

async def test_stream_yields_tokens(client):
    async with client.stream("POST", "/v1/chat/stream", json={"query": "test"}) as r:
        events = [line async for line in r.aiter_lines() if line.startswith("data:")]
    assert any("token" in e for e in events) and "done" in events[-1]
```

Testuj: happy path, validační hranice, error handlery (mock vyhodí LLMRateLimitError → 503 + Retry-After), streaming, auth (bez klíče → 401). Spouštění dev serveru: `uv run fastapi dev src/muj_projekt/api/main.py`; produkčně `fastapi run` / `uvicorn` (workers a deployment v Dílu 7).

## ✅ ÚKOLY K DÍLU 6

### Úkol 6.1 — RAG jako API
**Postup:** postav popsanou kostru nad RAG službou z Dílu 4: `/health` (ověří DB ping + přítomnost API klíčů, vrací verzi), `/v1/chat`, `/v1/chat/stream`, `/v1/documents` (POST ingest souboru — `UploadFile`). Lifespan pro LLM klienta a DB pool, error handlery, API key auth, slowapi limit.
**Knihovny:** fastapi, uvicorn, slowapi, python-multipart (upload).
**DoD:** `/docs` ukazuje plné schéma; streaming funguje z `curl -N`; 401/422/503 scénáře ověřeny ručně i testem.

### Úkol 6.2 — Testovací sada API
**Postup:** ≥ 12 testů dle 6.8 (happy, validace, auth, error handlery, streaming, rate limit — u slowapi otestuj 429 po překročení). Vše s dependency overrides, žádné reálné LLM volání.
**DoD:** `uv run pytest` zelené pod 10 s (důkaz, že nikde nevoláš síť); coverage API vrstvy ≥ 85 %.

### Úkol 6.3 — Zátěžový mini-test
**Postup:** napiš `scripts/load_test.py` (httpx + asyncio, 50 souběžných requestů na mock-backend variantu) a změř p50/p95 latenci a RPS; pak schválně vlož do route blokující `time.sleep(1)` a pozoruj kolaps throughputu.
**DoD:** NOTES.md se dvěma měřeními a vysvětlením, proč blokující volání v async routě položí celý server (event loop!). Tohle je fyzická demonstrace nejčastější async chyby — a hotová interview story.

## 🎤 Interview check — Díl 6

1. Walk me through a request's lifecycle in your FastAPI service, from JSON to response.
2. Why SSE for LLM streaming and not WebSockets? How do you report an error mid-stream?
3. How does dependency injection make your API testable? Show the override trick.
4. Where do you create your LLM client and DB pool, and why not per request?
5. A blocking pandas call sneaks into an async route — what happens under load and how do you fix it?
6. Which HTTP status codes do you return when the model provider rate-limits you, and why?

---
