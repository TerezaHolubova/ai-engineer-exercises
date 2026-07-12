# DÍL 14 — DEMO UI: ABY SI PROJEKT MOHL KAŽDÝ OSAHAT

*Cíl dílu: umět ke každému backendu rychle postavit slušné klikací demo — protože recruiter, hiring manager ani kamarád, který ti dává referral, nebude spouštět curl. Nejsi (a nemusíš být) frontend engineer; potřebuješ pragmatické minimum: Streamlit na dashboardy a interní nástroje, chat UI se streamingem, a slovník, kterým se domluvíš s frontendisty o API kontraktu.*

## 14.1 Kolik frontendu Applied AI Engineer potřebuje

Inzeráty občas zmiňují TypeScript/React — u Applied AI rolí je to skoro vždy „nice to have" a znamená to: *umí navrhnout API, které se frontendu dobře konzumuje, a postavit interní demo*. Přesně to pokrývá tento díl. Rozhodovací tabulka:

| Potřeba | Nástroj | Proč |
|---|---|---|
| Dashboard, interní tool, rychlé demo | **Streamlit** | Python, hotovo za hodiny; tvoje analytická DNA |
| Chat demo s minimem kódu | **Gradio** (`gr.ChatInterface`) | streaming chat na 15 řádků; standard v ML komunitě |
| Produktové UI pro zákazníky | React/Next.js — **frontendista** | tvoje role: čisté API + SSE kontrakt (Díl 6) |
| Demo v README | GIF/screencast | nikdo nespouští, každý kouká |

## 14.2 Streamlit — dashboard za odpoledne

Mentální model: skript se **přehraje celý znovu při každé interakci**; stav přežívá jen v `st.session_state`; drahé věci (DB připojení, načtená data, modely) obaluješ cache dekorátory. Kdo tohle pochopí, Streamlit umí — kdo ne, bojuje s ním.

```python
# uv add streamlit plotly
# dashboard.py — kostra cost dashboardu pro Projekt 3
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="LLM Ops Cockpit", layout="wide")

@st.cache_resource                      # objekty (klienti, connection pool) — jednou na proces
def get_langfuse_client(): ...

@st.cache_data(ttl=300)                 # data — cache s TTL; args jsou cache klíč
def load_traces(days: int): ...

st.title("LLM Ops Cockpit")
days = st.sidebar.slider("Období (dny)", 1, 30, 7)
df = load_traces(days)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Cost celkem", f"${df.cost.sum():.2f}",
          delta=f"{df.cost.sum() - load_traces(days*2).cost.sum()/2:+.2f} vs předchozí období")
c2.metric("Requestů", len(df))
c3.metric("p95 latence", f"{df.latency_ms.quantile(0.95):.0f} ms")
c4.metric("Cache hit rate", f"{df.cache_hit.mean():.0%}")

tab_cost, tab_lat, tab_eval = st.tabs(["Náklady", "Latence", "Eval trend"])
with tab_cost:
    st.plotly_chart(px.bar(df.groupby(["date", "model"], as_index=False).cost.sum(),
                           x="date", y="cost", color="model"), use_container_width=True)
```

`streamlit run dashboard.py` a máš interaktivní dashboard — pro tebe je to jen jiný rendering analytiky, kterou děláš roky. Poznámky: dashboard je **samostatná služba** (vlastní kontejner v compose, čte z Langfuse API / DB — nikdy nesahej dashboardem přímo do interních objektů API služby); multipage přes adresář `pages/`; auth pro veřejné demo nejjednodušeji přes `st.text_input` + porovnání tokenu, nebo schovej za reverse proxy.

## 14.3 Chat UI se streamingem

Streamlit má chat primitiva — a tady se propojí s tvým SSE endpointem z Dílu 6:

```python
# chat_app.py — klient tvého /v1/chat/stream
import json
import httpx
import streamlit as st

st.title("DataDocs Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:                      # přehrání historie (rerun!)
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if query := st.chat_input("Zeptej se na dokumentaci…"):
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    def stream_tokens():
        with httpx.stream("POST", f"{API_URL}/v1/chat/stream",
                          json={"query": query}, headers={"X-API-Key": API_KEY},
                          timeout=120) as r:
            for line in r.iter_lines():
                if line.startswith("data: "):
                    event = json.loads(line[6:])
                    if "token" in event:
                        yield event["token"]

    with st.chat_message("assistant"):
        answer = st.write_stream(stream_tokens())        # streaming vypsání — jeden řádek!
    st.session_state.messages.append({"role": "assistant", "content": answer})
```

Detaily, které povýší demo z „tutoriál" na „produkt": **zobrazuj citace** (po doběhnutí streamu vykresli `st.caption` se zdroji — RAG bez viditelných citací nedůvěryhodně splývá s ChatGPT), u agenta (P2) **streamuj průběh** („🔧 calling get_schema…" přes `st.status`), a přidej **feedback tlačítka** 👍/👎 (`st.feedback`), která zapisují do Langfuse (`langfuse.score(...)`) — uzavřeš tím smyčku human feedback → eval data, což je věta, která na pohovoru zazní skvěle.

Alternativa pro čistý chat: **Gradio** — `gr.ChatInterface(fn=stream_fn)` a je hotovo; hodí se, když UI nemá mít nic než chat.

## 14.4 Demo do README — GIF a hosted demo

- **GIF/screencast:** 20–40 s, jeden use-case od dotazu po odpověď s citacemi. Nástroje: vhs (skriptovatelné terminálové GIFy), OBS/Kap + konverze. Do README hned pod pitch — je to nejčtenější „řádek" celého repa.
- **Hosted demo:** Streamlit Community Cloud (zdarma, stačí veřejné repo) pro UI + tvoje Azure API pro backend; nebo obojí v ACA. Chraň rozpočet: rate limit (Díl 6), denní budget cap v gateway (P3 ho má jako feature — „demo se v půlnoci vypne, když protočí 2 $" je hezký detail do decisions.md), a nejlevnější model pro demo provoz.

## ✅ ÚKOLY K DÍLU 14
- [ ] **14.1 Chat UI pro P1:** chat s historií, streamingem, citacemi a feedback tlačítky zapisujícími do Langfuse. *DoD:* demo běží proti nasazenému API; GIF v README P1.
- [ ] **14.2 Dashboard pro P3:** kostra z 14.2 rozšířená o eval trend a A/B záložku. *DoD:* čte živá data z Langfuse; nasazený; GIF v README P3.
- [ ] **14.3 Agent průběh pro P2:** `st.status` kroky agenta živě + zobrazení finálního SQL a grafu. *DoD:* multi-step dotaz vizuálně sleduje trajektorii; GIF v README P2.

## 🎤 Interview check — Díl 14
1. How do you demo your projects to a non-technical stakeholder? (hosted demo, GIF, feedback loop)
2. What does your API contract look like for a frontend team consuming streaming responses? (SSE eventy, error-in-stream, request_id)
3. How does user feedback flow back into your evaluation data?

---
