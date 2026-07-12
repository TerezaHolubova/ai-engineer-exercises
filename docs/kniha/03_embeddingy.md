# DÍL 3 — EMBEDDINGY A VEKTOROVÉ VYHLEDÁVÁNÍ

*Cíl dílu: rozumět tomu, co embedding je a co není, umět postavit a změřit vyhledávání nad vlastními daty — dense, BM25, hybrid s RRF a reranking. Tohle je „retrieval" polovina RAG; Díl 4 přidá „generation". Tady se poprvé naplno projeví tvoje datařská výhoda: retrieval je datový problém.*

## 3.1 Co je embedding

**Embedding** je převod textu (nebo obrázku, kódu…) na vektor čísel — bod v prostoru o stovkách až tisících dimenzí — takový, že **sémanticky podobné texty leží blízko sebe**. Embedding model je neuronová síť (typicky encoder transformer) natrénovaná kontrastivně: páry souvisejících textů přitahovat, nesouvisející odpuzovat.

Zásadní intuice:

- Embedding zachycuje **význam, ne slova**. „Jak vrátím zboží?" a „reklamace a vrácení objednávky" skončí blízko sebe, přestože nesdílejí skoro žádné slovo. Přesně tohle keyword search neumí — a přesně proto embeddingy existují.
- Embedding je **ztrátová komprese**. Celý odstavec se zhustí do jednoho bodu; jemné detaily (čísla, jména, verze, negace!) se mohou ztratit. Důsledek: embedding search slabě rozlišuje „smlouvu lze vypovědět" vs „smlouvu nelze vypovědět" a tápe u přesných identifikátorů („ORD-12345", „error 0x80070005"). Proto později hybrid search.
- Embedding má smysl **jen v rámci jednoho modelu**. Vektory ze dvou různých modelů jsou nesrovnatelné — a proto změna embedding modelu znamená **re-embednout celý korpus**. Ukládej si u každého vektoru název a verzi modelu (metadata!), plánuj migrační cestu.

### Embedding modely v praxi

| Model | Dim | Poznámka |
|---|---|---|
| OpenAI `text-embedding-3-small` | 1536 | levný default přes API, dobrá multilingvalita |
| OpenAI `text-embedding-3-large` | 3072 | kvalitnější; podporuje zkrácení dimenzí (`dimensions=1024`) |
| `BAAI/bge-m3` (open-source) | 1024 | výborný multilingvální (čeština!), lokálně zdarma, dense+sparse |
| `intfloat/multilingual-e5-large` | 1024 | silná multilingvální alternativa |
| Cohere `embed-v3/v4` | 1024+ | API, silný na rerank ekosystém |

Pro výběr se dívej na **MTEB leaderboard** (Massive Text Embedding Benchmark, huggingface.co/spaces/mteb/leaderboard) — ale finální rozhodnutí dělej vlastním evalem na vlastních datech (3.8): pořadí na benchmarku se na konkrétní doméně běžně přehazuje.

```python
# Varianta A — přes API (OpenAI)
from openai import AsyncOpenAI
client = AsyncOpenAI()

async def embed_texts(texts: list[str], model: str = "text-embedding-3-small") -> list[list[float]]:
    resp = await client.embeddings.create(model=model, input=texts)  # batch až 2048 položek
    return [d.embedding for d in resp.data]

# Varianta B — lokálně (sentence-transformers)
# uv add sentence-transformers
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("BAAI/bge-m3")            # stáhne se z HF hub (~2GB)
vectors = model.encode(
    ["Jak vrátím zboží?", "reklamace a vrácení objednávky"],
    normalize_embeddings=True,       # normalizace → cosine ≡ dot product (rychlejší)
    batch_size=64,
    show_progress_bar=True,
)
```

**Praktické poznámky:**
- **Batchuj.** Embedding po jednom kusu je řádově pomalejší a dražší; API berou stovky textů na request, lokální modely batch_size podle RAM/GPU.
- **E5/bge rodina vyžaduje prefixy** („query: …" vs „passage: …") u některých verzí — čti model card! Zapomenutý prefix tiše degraduje kvalitu o desítky procent a nikde nevyskočí chyba. (bge-m3 prefixy nepotřebuje.)
- Query a dokument embeduj **stejným modelem a stejným způsobem** — zní to triviálně, ale nesymetrické zpracování je častý tichý bug.

## 3.2 Podobnost vektorů

- **Cosine similarity** — kosinus úhlu mezi vektory; ignoruje délku, měří jen směr. Rozsah ⟨−1, 1⟩, u textových embeddingů prakticky ⟨0, 1⟩. Default pro RAG.
- **Dot product** — skalární součin; u **normalizovaných** vektorů je identický s cosine (a rychlejší — proto `normalize_embeddings=True`).
- **Euclidean (L2)** — geometrická vzdálenost; u normalizovaných vektorů monotónně svázaná s cosine, pořadí výsledků vyjde stejně.

```python
import numpy as np

def cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
```

⚠️ **Skóre nejsou pravděpodobnosti a nejsou přenosné mezi modely.** Cosine 0.83 u jednoho modelu může znamenat „velmi podobné", u jiného „sotva související". Prahy (např. pro semantic cache) kalibruj empiricky na vlastních datech, nikdy je nepřenášej z tutoriálů.

## 3.3 ANN indexy — proč vyhledávání škáluje

Naivní vyhledávání porovná query se **všemi** vektory: O(N). Do ~100K vektorů v pohodě (NumPy to zvládne v milisekundách); nad miliony nastupuje **ANN (Approximate Nearest Neighbor)** — obětuješ špetku přesnosti (recall ~95–99 %) za řádové zrychlení.

**HNSW (Hierarchical Navigable Small World)** — dominantní algoritmus (pgvector, Qdrant, Weaviate…): vícevrstvý graf, kde horní řídké vrstvy slouží k rychlé navigaci „zhruba správným směrem" a spodní hustá vrstva k dolaďění. Vyhledávání = greedy sestup grafem, O(log N).

Parametry, které reálně ladíš:
- **m** — počet hran na uzel (víc = přesnější, víc paměti; default 16),
- **ef_construction** — šířka prohledávání při stavbě indexu (víc = kvalitnější index, pomalejší build; 64–200),
- **ef_search** — šířka prohledávání při dotazu (víc = vyšší recall, vyšší latence; ladí se za běhu — tohle je tvůj hlavní runtime knob recall↔latence).

Ještě potkáš: **IVFFlat** (clustering, levnější build, obecně nižší recall než HNSW — druhá možnost v pgvector) a **kvantizaci** (int8/binary komprese vektorů — 4–32× méně paměti za mírnou ztrátu přesnosti; umí Qdrant).

## 3.4 Vektorové databáze

Vektorová DB = úložiště vektorů + ANN index + **filtrování podle metadat** + CRUD + (u lepších) hybrid search. Výběr v praxi řídí deployment model a existující infrastruktura, ne benchmarky:

| DB | Typ | Kdy |
|---|---|---|
| **pgvector** | extension PostgreSQL | máš/chceš Postgres; jedna DB pro data i vektory; default volba |
| **Qdrant** | dedikovaná, OSS, Rust | výkon, kvantizace, pokročilé filtry během HNSW traversalu; self-host v Dockeru |
| Pinecone | managed SaaS | nechceš nic provozovat; platíš za pohodlí |
| Weaviate | OSS/managed | nativní hybrid search out-of-the-box |
| Chroma | embedded | prototypy, lokální experimenty |
| Databricks Vector Search | součást Databricks | korpus žije v Delta tabulkách — tvoje domácí půda |

Pro tuto knihu: **pgvector** jako primární (SQL! tvoje síla) a **Qdrant** jako srovnání (úkol 3.5). V portfolio projektech použiješ obě, což ti dá na pohovor odpověď podloženou vlastním měřením.

### pgvector prakticky

```bash
# docker-compose.yml
services:
  db:
    image: pgvector/pgvector:pg17
    environment:
      POSTGRES_USER: rag
      POSTGRES_PASSWORD: rag
      POSTGRES_DB: rag
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
volumes:
  pgdata:
```

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE chunks (
    id          text PRIMARY KEY,
    document_id text NOT NULL,
    text        text NOT NULL,
    source      text NOT NULL,
    metadata    jsonb NOT NULL DEFAULT '{}',
    embedding   vector(1536) NOT NULL        -- dimenze = dimenze TVÉHO modelu
);

-- HNSW index pro cosine distance
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 100);

-- Top-k podobnostní dotaz: <=> je cosine DISTANCE (1 - similarity), řadíme vzestupně
SELECT id, text, source, 1 - (embedding <=> $1) AS score
FROM chunks
WHERE metadata->>'lang' = 'cs'          -- metadata filtr, obyčejné SQL!
ORDER BY embedding <=> $1
LIMIT 10;
```

Operátory: `<=>` cosine distance, `<#>` negativní dot product, `<->` L2. To, že filtry, joiny a agregace nad výsledky píšeš v SQL, je přesně důvod, proč je pgvector pro tebe ideální vstupní bod — žádné nové query API, jen nový datový typ.

```python
# Python klient — uv add "psycopg[binary]" pgvector
import psycopg
from pgvector.psycopg import register_vector

async def search(conn: psycopg.AsyncConnection, query_vec: list[float], top_k: int = 10):
    await register_vector(conn)
    rows = await conn.execute(
        """SELECT id, text, source, 1 - (embedding <=> %s) AS score
           FROM chunks ORDER BY embedding <=> %s LIMIT %s""",
        (query_vec, query_vec, top_k),
    )
    return await rows.fetchall()
```

### Qdrant prakticky

```python
# docker run -p 6333:6333 qdrant/qdrant   |   uv add qdrant-client
from qdrant_client import AsyncQdrantClient, models

qc = AsyncQdrantClient(url="http://localhost:6333")

await qc.create_collection(
    collection_name="chunks",
    vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE),
)

await qc.upsert("chunks", points=[
    models.PointStruct(id=i, vector=vec, payload={"text": t, "source": s, "lang": "cs"})
    for i, (vec, t, s) in enumerate(data)
])

hits = await qc.query_points(
    "chunks", query=query_vec, limit=10,
    query_filter=models.Filter(must=[
        models.FieldCondition(key="lang", match=models.MatchValue(value="cs")),
    ]),
)
```

Qdrant filtruje **během** HNSW průchodu (ne až po něm) — u silně selektivních filtrů drží recall tam, kde post-filtering přístupy ztrácejí výsledky. Tohle je dobrý „hloubkový detail" na pohovor.

## 3.5 BM25 — keyword search není mrtvý

**BM25** je zlatý standard lexikálního vyhledávání (evoluce TF-IDF): skóruje dokument podle výskytu slov z dotazu, s tlumením opakování (saturace TF), vážením vzácných slov (IDF) a normalizací délky dokumentu.

Kde BM25 vyhrává nad vektory: **přesné shody** — jména, ID objednávek, SKU, error kódy, čísla paragrafů, verze („v2.3.1"), odborné zkratky. Kde prohrává: synonyma, parafráze, cross-lingvální dotazy. Přesně zrcadlové silné/slabé stránky vůči embeddingům → proto se kombinují.

```python
# uv add bm25s   (moderní rychlá implementace; alternativa rank-bm25 je pomalejší)
import bm25s

corpus = [c.text for c in chunks]
tokenized = bm25s.tokenize(corpus)          # pro češtinu zvaž vlastní tokenizaci + lowercase
retriever = bm25s.BM25()
retriever.index(tokenized)

results, scores = retriever.retrieve(bm25s.tokenize("vrácení zboží ORD-12345"), k=10)
```

Pro češtinu: minimálně lowercase + odstranění diakritiky u obou stran, ideálně lemmatizace (knihovna **simplemma** — lehká, bez modelů: `uv add simplemma`). Bez toho BM25 nespáruje „smlouvy" s „smlouva". V produkci BM25 typicky obstará Postgres full-text search (`tsvector`), Elasticsearch/OpenSearch, nebo nativní sparse vektory v Qdrant/Weaviate.

## 3.6 Hybrid search a Reciprocal Rank Fusion

**Hybrid search** = spusť dense i BM25 paralelně a slouč výsledky. Produkční standard: typicky zvedá kvalitu retrievalu o vysoké jednotky až desítky procent, protože oba systémy selhávají na jiných dotazech.

Sloučení dvou nesouměřitelných skóre (cosine ~0.8 vs BM25 ~14.2) řeší **RRF (Reciprocal Rank Fusion)** — geniálně jednoduchý trik: ignoruj skóre, počítej jen **pořadí**:

RRF_score(d) = Σ přes retrievery 1 / (k + rank_r(d)), kde k ≈ 60 (tlumí dominanci top pozic).

```python
def rrf_fuse(rankings: list[list[str]], k: int = 60, top_n: int = 10) -> list[tuple[str, float]]:
    """rankings: seznamy id seřazené každým retrieverem od nejlepšího."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

fused = rrf_fuse([dense_ids, bm25_ids])
```

Dokument, který je top-5 v obou seznamech, porazí dokument, který je #1 v jednom a nikde v druhém — a přesně to chceš. RRF nemá co ladit (jen k), nevyžaduje kalibraci skóre a triviálně přibírá třetí retriever (např. sparse embeddingy). Umíš-li napsat RRF zpaměti na whiteboard (10 řádků!), máš na pohovoru vystaráno u celé jedné třídy otázek.

## 3.7 Reranking — druhé, přesnější síto

Embedding search používá **bi-encoder**: query a dokument se zakódují **nezávisle** a porovnají až jako vektory. Rychlé (vektory dokumentů jsou předpočítané), ale ztrátové. **Cross-encoder (reranker)** čte query a dokument **společně** jedním průchodem transformeru — attention mezi slovy dotazu a dokumentu → výrazně přesnější skóre relevance. Cena: nelze předpočítat, každý pár se počítá při dotazu.

Produkční vzor **retrieve-then-rerank**: levné hrubé síto (hybrid, top 20–50 kandidátů) → drahé jemné síto (cross-encoder přeskóruje kandidáty) → top 3–8 do LLM.

```python
# uv add sentence-transformers
from sentence_transformers import CrossEncoder

reranker = CrossEncoder("BAAI/bge-reranker-v2-m3")   # multilingvální, zvládá češtinu

def rerank(query: str, candidates: list[str], top_k: int = 5) -> list[tuple[str, float]]:
    scores = reranker.predict([(query, c) for c in candidates])
    ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
    return ranked[:top_k]
```

Alternativy: API rerankery (Cohere Rerank, Voyage) — bez lokálního modelu, za peníze. Kdy reranking přidat: když recall@20 je dobrý, ale precision@5 špatná (správný dokument „tam je, ale moc nízko"). Kdy ne: latence extrémně kritická a hybrid už stačí — reranker přidává desítky až stovky ms.

## 3.8 Evaluace retrievalu — bez čísel se nehádej

Retrieval se měří **nezávisle na generování** (levné, rychlé, bez LLM). Potřebuješ testovací sadu: dotazy + id relevantních chunků (ground truth). I 30–50 ručně anotovaných dotazů úplně změní kvalitu tvého rozhodování.

Metriky:
- **Recall@k** — podíl relevantních dokumentů, které se dostaly do top-k. Hlavní metrika pro RAG: co retrieval nenajde, to LLM nemá.
- **Precision@k** — podíl top-k, který je relevantní (balast v kontextu = šum + tokeny).
- **MRR (Mean Reciprocal Rank)** — 1/pozice prvního relevantního, průměr přes dotazy; měří „jak vysoko je první dobrý zásah".
- **nDCG@k** — zohledňuje odstupňovanou relevanci a pozice; standard v IR literatuře.

```python
def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    return len(set(retrieved[:k]) & relevant) / len(relevant) if relevant else 0.0

def mrr(all_retrieved: list[list[str]], all_relevant: list[set[str]]) -> float:
    total = 0.0
    for retrieved, relevant in zip(all_retrieved, all_relevant):
        for i, doc_id in enumerate(retrieved, start=1):
            if doc_id in relevant:
                total += 1.0 / i
                break
    return total / len(all_retrieved)
```

Workflow, který si osvoj (a který je jádrem portfolio Projektu 1): každá změna (jiný embedding model, chunk size, +BM25, +reranker, ef_search) = **jeden řádek v porovnávací tabulce** s recall@5, MRR a latencí. Rozhoduješ podle tabulky, ne podle dojmu z tří ručních dotazů. Tohle je doslova tvá dosavadní analytická práce — jen nad novým druhem dat.

## ✅ ÚKOLY K DÍLU 3

Společný dataset pro celý díl (a později Díl 4): stáhni ~100–300 českých dokumentů, které znáš — např. články z blogu, dokumentaci, nebo veřejné FAQ (dobře funguje dokumentace nějakého českého e-shopu/banky, nebo česká Wikipedie k jednomu tématu). Ulož jako `data/corpus/*.md`.

### Úkol 3.1 — Embedding pipeline
**Postup:** `services/embedding.py`: (1) načti korpus, nasekej naivně po odstavcích (pořádný chunking až v Dílu 4); (2) embedni lokálně přes sentence-transformers (bge-m3) v batchích; (3) k tomu Pydantic model `EmbeddedChunk` (z úkolu 1.2 rozšiř o `embedding`, `embedding_model`); (4) ulož do parquet (**polars** nebo pandas) jako mezivrstvu.
**Knihovny:** sentence-transformers, polars/pandas, pydantic.
**DoD:** parquet s ≥500 chunky, sloupec embedding_model vyplněn; log s dobou běhu a rychlostí (chunks/s) pro batch_size 8 vs 64.

### Úkol 3.2 — pgvector: naplnění a dotazy
**Postup:** (1) docker-compose s pgvector (viz 3.4); (2) `scripts/load_pgvector.py` nahraje parquet do tabulky chunks (psycopg, `executemany` nebo COPY); (3) vytvoř HNSW index; (4) `services/dense_search.py` s async funkcí `dense_search(query, top_k, filters)`; (5) vyzkoušej 10 dotazů a ručně posuď výsledky.
**Knihovny:** psycopg[binary], pgvector, docker compose.
**DoD:** dotaz vrací top-10 s rozumnou relevancí; metadata filtr přes JSONB funguje; EXPLAIN ANALYZE ukazuje použití HNSW indexu (napiš si do NOTES.md, jak se to pozná).

### Úkol 3.3 — BM25 + hybrid s RRF
**Postup:** (1) `services/bm25_search.py` přes bm25s s CZ normalizací (lowercase, bez diakritiky přes `unicodedata`, volitelně simplemma); (2) `services/hybrid.py`: spusť dense a BM25 paralelně (`asyncio.gather` — BM25 obal `asyncio.to_thread`), sluč vlastní `rrf_fuse`; (3) vymysli 5 dotazů, kde vyhraje BM25 (přesná jména/kódy), a 5, kde dense (parafráze) — ověř.
**DoD:** hybrid vrací pro obě skupiny dotazů lepší nebo stejné výsledky než každý retriever sám; RRF implementace pokrytá unit testy (fúze dvou známých rankingů = ručně spočítaný výsledek).

### Úkol 3.4 — Retrieval evaluace
**Postup:** (1) ručně anotuj 30 dotazů → relevantní chunk id (formát JSONL: `{"query": ..., "relevant_ids": [...]}`) — ano, je to otrava, a je to nejcennější hodina tohoto dílu; (2) `services/retrieval_eval.py`: spočítej recall@5, recall@10, MRR pro dense / BM25 / hybrid / hybrid+rerank; (3) vygeneruj markdown tabulku výsledků (rich nebo ručně) do `reports/retrieval_eval.md`.
**DoD:** tabulka 4 metody × 3 metriky + průměrná latence; jednoznačný závěr v 5 větách. Tuhle tabulku doslova ukážeš na pohovoru.

### Úkol 3.5 — Qdrant srovnání
**Postup:** stejný korpus nalij do Qdrantu, zopakuj eval z 3.4, přidej řádky do tabulky; vyzkoušej kvantizaci (`ScalarQuantization`) a změř dopad na recall a paměť.
**DoD:** tabulka rozšířená o Qdrant; NOTES.md s odpovědí na otázku „kdy bych volila pgvector a kdy Qdrant" — vlastními slovy, podloženo vlastními čísly.

### Úkol 3.6 — Reranker
**Postup:** zapoj bge-reranker-v2-m3 za hybrid (top-20 → top-5), přeměř eval, změř přidanou latenci (percentily p50/p95 přes `time.perf_counter` na 30 dotazech).
**DoD:** finální tabulka s rerank řádkem; závěr „stojí reranker za X ms latence?" podložený čísly.

## 🎤 Interview check — Díl 3

1. What is an embedding, and what information does it lose? Give a concrete failure case.
2. Why can't you compare vectors from two different embedding models? What's your migration plan when changing models?
3. Explain HNSW at a high level. Which parameter trades recall for latency at query time?
4. When does BM25 beat dense retrieval? Design a hybrid setup and explain RRF (write it!).
5. Bi-encoder vs cross-encoder: difference, and why not use a cross-encoder for everything?
6. Which retrieval metrics do you track and why is recall@k the primary one for RAG?
7. pgvector vs a dedicated vector DB — how do you choose? (odpověz vlastními výsledky z úkolů 3.4–3.5)

---
