# DÍL 7 — DOCKER A CI/CD: REPRODUKOVATELNOST A AUTOMATIZACE

*Cíl dílu: služba z Dílu 6 poběží identicky na tvém stroji, v CI i v cloudu (Docker), a každý push projde automatickou branou kvality (GitHub Actions). Z Azure DevOps znáš koncepty pipeline důvěrně — tady je jen přeložíme do GitHub ekosystému, který dominuje open-source portfoliím a startupovým inzerátům.*

## 7.1 Docker — mentální model

- **Image** = zmrazený souborový systém + metadata (jak spustit). Vzniká z **Dockerfile** vrstvu po vrstvě; každá instrukce = vrstva, vrstvy se **cachují** — pořadí instrukcí proto určuje rychlost rebuildů.
- **Container** = běžící instance image, izolovaný proces. **Efemérní**: co není ve volume, po restartu zmizí (logy → stdout, data → DB/volume, nikdy do kontejneru).
- **Registry** = úložiště images (GitHub Container Registry — ghcr.io, Azure Container Registry).

Proč to celé: „u mě to funguje" přestává existovat. Stejný image běží u tebe, v CI a v Azure Container Apps — rozdíl je jen v env proměnných a secrets.

## 7.2 Produkční Dockerfile pro Python/uv aplikaci

```dockerfile
# ---------- STAGE 1: builder ----------
FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# Nejdřív JEN závislosti — mění se zřídka → vrstva se cachuje
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# Až pak kód — mění se pořád, ale rebuild už jen tuhle levnou vrstvu
COPY src/ src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# ---------- STAGE 2: runtime ----------
FROM python:3.12-slim
RUN groupadd -r app && useradd -r -g app app     # NIKDY neběž jako root
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c \
    "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"
CMD ["uvicorn", "muj_projekt.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Každý řádek je odpověď na interview otázku:
- **Multi-stage:** builder má uv a build nástroje, runtime jen venv + kód → menší image, menší attack surface.
- **`--frozen`:** instaluje přesně `uv.lock`; když lock nesedí s pyproject, build spadne — reprodukovatelnost vynucená, ne doufaná.
- **Pořadí COPY:** závislosti před kódem = změna kódu nespouští reinstalaci závislostí (rozdíl 3 s vs 3 min na každém buildu).
- **Non-root user:** bezpečnostní baseline; security scan to jinak vyhodí jako nález.
- **`PYTHONUNBUFFERED=1`:** logy tečou hned do stdout (jinak se ztrácejí v bufferu při pádu).
- **`.dockerignore`** nezapomeň: `.venv`, `.git`, `data/`, `.env` (!), `__pycache__`, `tests/`.

Workers: v kontejnerizovaném světě spouštěj **1 uvicorn proces na kontejner** a škáluj počtem replik (to je práce orchestrátoru — Container Apps, Kubernetes). `--workers 4` má smysl na holém VM bez orchestrátoru.

## 7.3 docker compose — celý stack lokálně

```yaml
# docker-compose.yml — API + pgvector + (později) Langfuse
services:
  api:
    build: .
    ports: ["8000:8000"]
    env_file: .env                    # secrets zůstávají mimo image!
    environment:
      DATABASE_URL: postgresql://rag:rag@db:5432/rag   # hostname = jméno služby
    depends_on:
      db: {condition: service_healthy}
  db:
    image: pgvector/pgvector:pg17
    environment: {POSTGRES_USER: rag, POSTGRES_PASSWORD: rag, POSTGRES_DB: rag}
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U rag"]
      interval: 5s
      retries: 10
volumes:
  pgdata:
```

`docker compose up --build` = celé prostředí jedním příkazem; přesně tohle chce vidět hodnotitel take-home úkolu v README („How to run"). Služby se navzájem vidí přes DNS jménem služby; `depends_on` s healthcheckem řeší klasiku „API startuje dřív než DB".

## 7.4 GitHub Actions — CI brána kvality

Koncepty znáš z Azure DevOps: pipeline → **workflow** (YAML v `.github/workflows/`), stage/job → **job**, task → **step/action**, agent → **runner**. Překladová tabulka hotová, jdeme na věc:

```yaml
# .github/workflows/ci.yml
name: CI
on:
  push: {branches: [main]}
  pull_request:

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with: {enable-cache: true}
      - run: uv sync --frozen
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src
      - run: uv run pytest --cov=src --cov-fail-under=80
        env:
          ANTHROPIC_API_KEY: test-not-used    # testy MUSÍ běžet bez reálných klíčů (mocky!)

  docker:
    runs-on: ubuntu-latest
    needs: quality
    steps:
      - uses: actions/checkout@v4
      - uses: docker/build-push-action@v6
        with:
          context: .
          push: ${{ github.ref == 'refs/heads/main' }}
          tags: ghcr.io/${{ github.repository }}:${{ github.sha }}
      # push do ghcr vyžaduje: permissions: {packages: write} + docker/login-action
```

Zásady:
- **PR = brána:** lint, typy, testy, build. Branch protection na main → nic červeného se nemergne. I v sólo portfoliu pracuj přes PR — historie PR s zelenými checks je vidět a působí profesionálně.
- **Testy v CI bez API klíčů.** Když testy potřebují reálný LLM klíč, jsou to evaluace, ne testy — a patří do jiného workflow (nightly, Díl 8).
- **Secrets** v GitHub Settings → Secrets; do workflow přes `${{ secrets.X }}`; nikdy v YAML.
- Matrix builds, caching uv, concurrency limity — doplň, až budou potřeba; CI má být rychlá (< 5 min), jinak ji lidi obcházejí.

## 7.5 CD — nasazení (náhled, plně v Dílu 9)

Continuous deployment doplní třetí job: po úspěšném buildu na main → deploy image do Azure Container Apps (`azure/login` + `az containerapp update --image ...`). Vzor **build once, deploy many**: tentýž image (tag = commit SHA, ne `latest`!) jde do stagingu i produkce, mění se jen konfigurace. Rollback = deploy předchozího SHA — proto se immutable tagy vyplácejí.

## 7.6 Kvalita repa — co uvidí recruiter za 90 sekund

Checklist pro každé portfolio repo (hodnotitelé take-home úkolů to přiznávají otevřeně: README a „how to run" čtou dřív než kód):

- [ ] **README:** co to je (2 věty) → architektura (diagram — stačí **Mermaid** blok, GitHub ho vykreslí) → demo (GIF/screenshot) → **How to run: `docker compose up`** → eval výsledky (tabulka!) → design decisions & trade-offs.
- [ ] Zelený CI badge, testy, lock file, `.env.example` (šablona bez hodnot).
- [ ] Žádné: notebooky v rootu, `final_v2.py`, zakomentované bloky kódu, commitnutá `.env` (⚠️ klíč v historii = klíč kompromitovaný → rotace; `git filter-repo` na vyčištění, ale klíč stejně zneplatni).
- [ ] Commity vyprávějí příběh (`feat: add RRF fusion`, `perf: batch embeddings`), ne `update`, `fix2`.

## ✅ ÚKOLY K DÍLU 7

### Úkol 7.1 — Dockerizace API
**Postup:** multi-stage Dockerfile dle 7.2 + `.dockerignore`; compose s API + pgvector; ověř identické chování lokálně vs v kontejneru.
**DoD:** `docker compose up --build` → funkční `/docs` do 60 s od studeného startu; `docker image ls` ukazuje runtime image < 400 MB; kontejner běží jako non-root (`docker exec ... whoami`).

### Úkol 7.2 — CI pipeline
**Postup:** workflow dle 7.4; schválně rozbij formátování a typ → ověř červený build → oprav; zapni branch protection na main (require CI).
**DoD:** badge v README; PR s červeným → zeleným průběhem v historii (nechej ho tam — je to důkaz procesu).

### Úkol 7.3 — Build & push image
**Postup:** rozšiř CI o build a push do ghcr.io s tagem SHA; stáhni image z registru na čistém stroji/v novém adresáři a spusť.
**DoD:** `docker run ghcr.io/<ty>/<repo>:<sha>` funguje bez klonu repa; NOTES.md: proč tagovat SHA a ne latest (rollback story).

## 🎤 Interview check — Díl 7

1. Explain your Dockerfile line by line — why multi-stage, why this COPY order, why non-root?
2. How do you guarantee CI installs exactly the dependencies you developed against?
3. Your tests call an LLM — what belongs in CI and what belongs in a nightly eval run?
4. What's "build once, deploy many," and how do you roll back?
5. Why one process per container? When would you use multiple uvicorn workers?

---
