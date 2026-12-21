# Rehla: Egypt Travel Intelligence, an Agentic RAG System

*Rehla (رحلة) means "journey" in Arabic.*

Rehla is an Egypt travel assistant built with **LangChain** and **LangGraph**. It:

- **answers travel questions** from 16 curated travel guides, with sources
- **looks up exact facts** (ticket prices, opening hours, visit times) in a structured catalog of 55 sites
- **plans trips** around a number of days, a budget, interests and the cities you choose
- **checks every itinerary** in code (hours per day, transfers, distances, chosen cities, budget) and repairs it
- **pauses for the traveller** twice: to ask for missing details, and to approve the plan before it is delivered

An optional **LoRA (PEFT)** DistilBERT classifier can route requests without an LLM call, with the LLM as fallback.

| Course requirement | Where it is implemented |
|---|---|
| Custom domain and knowledge base | `data/` (16 Markdown guides, `places.json`, `transfers.json`) → `src/egypt_travel/ingestion/index.py` (header-aware chunking, HuggingFace embeddings, Chroma) |
| Conditional routing (intent, complexity, data source) | `router` node + `route_by_intent` edge: 5 paths. Intent picks the data source (vector store, catalog or none); complexity sets retrieval depth (k = 4 or 8) |
| Iterative feedback and self-correction | Three capped loops: document grader → query rewrite; answer grounding check → regenerate; itinerary checker → planner repair |
| Human-in-the-loop | `interrupt()` + SQLite checkpointer: pause 1 asks for missing details, pause 2 lets the traveller approve, revise or reject the plan |
| UI | Six-page Streamlit app (`app/`) showing the route, every loop and both pauses |
| PEFT (bonus) | LoRA (r = 8) on `distilbert-base-uncased` → hybrid router (`src/egypt_travel/peft_router/`) |

---

## 1. Architecture

17 nodes, 7 conditional edges, 3 capped loops and 2 interrupts in one `StateGraph`. The state is saved after every node.

```mermaid
flowchart TD
    S([User message]) --> R{router<br/>LLM or LoRA + LLM}
    R -->|general_chat| G[general_chat] --> F
    R -->|out_of_scope| O[out_of_scope] --> F
    R -->|facts_lookup| FL[facts_lookup<br/>structured catalog]
    FL -->|site found| GA
    FL -->|no match| RT
    R -->|guide_qa| RT[retrieve<br/>k = 4 or 8 by complexity]
    R -->|trip_plan| ER[extract_requirements]
    ER -->|days or budget missing| PC[prepare_clarification] --> AC[["⏸ ask_clarification<br/>HITL pause 1"]] --> ER
    ER -->|complete| RT
    RT --> GD{grade_documents<br/>evaluator}
    GD -->|fewer than 2 relevant, max 2 rewrites| RW[rewrite_query] --> RT
    GD -->|question| GA[generate_answer] --> GAN{grade_answer<br/>grounded? answers?}
    GAN -->|not grounded, max 1 retry| GA
    GAN -->|off-topic| RW
    GAN -->|ok or cap reached| F
    GD -->|trip| P[plan_itinerary] --> V{validate_itinerary<br/>hours · transfers · distance<br/>cities · budget}
    V -->|errors, max 2 repairs| P
    V -->|ok or cap reached| RI[render_itinerary] --> HR[["⏸ human_review<br/>HITL pause 2"]]
    HR -->|request changes| P
    HR -->|approve or reject| F([finalize → END])
```

PNG versions for slides and the report: [`docs/diagrams/architecture.png`](docs/diagrams/architecture.png), [`docs/diagrams/langgraph_compiled.png`](docs/diagrams/langgraph_compiled.png) (drawn by LangGraph from the compiled graph), [`docs/diagrams/state_schema.png`](docs/diagrams/state_schema.png), [`docs/diagrams/hitl_sequence.png`](docs/diagrams/hitl_sequence.png).

### State schema

```mermaid
classDiagram
    class AgentState {
      messages: list~AnyMessage~  (add_messages reducer)
      question: str
      intent: str  (5 routes)
      complexity: str  (simple or complex)
      route_reason: str
      router_backend: str  (llm or lora)
      search_query: str
      documents: list~Document~
      relevant_count: int
      missing_info: str
      retrieval_attempts: int
      answer_attempts: int
      answer_issue: str
      answer_off_topic: bool
      requirements: dict  (days, budget, style, interests, cities)
      clarification_rounds: int
      itinerary: dict  (days, style, cost)
      issues: list~dict~
      plan_revisions: int
      human_feedback: str
      review_status: str
      answer: str
      trace: list~dict~  (resets each turn)
    }
```

### HITL pause and resume

```mermaid
sequenceDiagram
    actor U as Traveller
    participant UI as Streamlit
    participant G as LangGraph
    participant CP as SQLite checkpointer
    U->>UI: "Plan an Egypt trip, I love history"
    UI->>G: stream(new_turn, thread_id)
    G->>CP: save state after every node
    G-->>UI: interrupt {type: clarification, question}
    UI-->>U: ⏸ "How many days, and what budget?"
    U->>UI: "7 days, 1000 USD"
    UI->>G: Command(resume="7 days, 1000 USD")
    G->>CP: load checkpoint, continue
    Note over G: retrieve → grade → plan → check ↺ repair
    G-->>UI: interrupt {type: itinerary_review, draft, cost, issues}
    U->>UI: Approve / Request changes / Discard
    UI->>G: Command(resume={action, feedback})
    G-->>UI: final plan (saved to My itineraries)
```

### Design decisions

- **Typed decisions.** Every LLM decision is a Pydantic schema from `with_structured_output`, so edges branch on fields, not on parsed text. `RobustStructured` retries when a free model skips or breaks the tool call.
- **Numbers are checked in code.** The itinerary checker is plain Python (haversine distances, the transfer table, ticket prices, daily costs). It cannot hallucinate, and it also fixes mechanical problems itself: it adds missing transfers, removes sights outside the chosen cities, and fits the budget by choosing a cheaper style or dropping the costliest tickets.
- **Interrupt nodes stay small.** LangGraph re-runs an interrupted node from the top when it resumes, so the LLM work happens in the node before each `interrupt()`.
- **Every loop is capped.** The counters live in the state and the caps in the settings (also adjustable in the app sidebar). Errors only the traveller can fix, such as an impossible budget, skip the repair loop.
- **Swappable dependencies.** Nodes are built from a `Deps` object (models, vector store, catalog), so the same graph runs on Groq, OpenAI or an offline mock. Tests and CI need no API key.

---

## 2. Repository layout

```
├── app/
│   ├── streamlit_app.py          # UI entry: sidebar + page router (run this)
│   ├── views/                    # overview, explore, plan, assistant, itineraries, insights
│   └── ui/                       # theme, components, illustrations, cached agent, saved-trips store
├── data/                         # knowledge base: guides/*.md, places.json, transfers.json
├── src/egypt_travel/
│   ├── config.py                 # settings from .env
│   ├── llm.py                    # model factories + RobustStructured
│   ├── mock_llm.py               # scripted LLM for tests and offline demos
│   ├── catalog.py                # structured data loader
│   ├── prompts.py                # every prompt in one place
│   ├── ingestion/index.py        # chunking, embeddings, Chroma or in-memory store
│   ├── tools/itinerary_checks.py # deterministic checker + auto-fixes
│   ├── graph/{state,schemas,nodes,edges,builder}.py
│   ├── runner.py                 # run_turn / resume, used by the UI, CLI and evaluation
│   └── peft_router/{dataset,train,router}.py
├── scripts/                      # ingest.py, train_lora_router.py, chat_cli.py
├── eval/                         # datasets.py, run_eval.py -> results/
├── tests/                        # pytest, mock LLM: branches, loops, HITL, checker, UI pages
├── docs/diagrams/                # architecture, state schema, HITL sequence, compiled graph
├── docs/screenshots/             # UI screenshots
├── notebooks/                    # the course notebook (step-by-step build)
└── .env.example                  # copy to .env
```

---

## 3. Setup

### Local

Requires Python 3.10 or newer.

```bash
git clone <repo-url> && cd egypt-travel-agentic-rag
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                         # add requirements-peft.txt for the LoRA router
cp .env.example .env                                    # then put your key in .env
python scripts/ingest.py                                # build the vector index (once)
streamlit run app/streamlit_app.py                      # http://localhost:8501
```

Optional terminal client: `python scripts/chat_cli.py`.

**Choose a provider in `.env`:**

| Provider | Settings | Notes |
|---|---|---|
| Groq (free) | `LLM_PROVIDER=groq`, `GROQ_API_KEY=gsk_...` | Key from console.groq.com. Free tier: about 100 requests per model per day on some accounts; one trip plan uses 8–12 calls |
| OpenAI (paid) | `LLM_PROVIDER=openai`, `OPENAI_API_KEY=sk-...` | Also switches embeddings to OpenAI unless `EMBEDDINGS_PROVIDER` is set |
| Offline demo | `LLM_PROVIDER=mock` | No key; scripted answers. For testing the UI and the tests |

The app is **standalone**: it builds the agent itself on first load (1–3 minutes, then cached), so you do not need to run the notebook. If `chromadb` will not install, set `VECTOR_STORE=memory`.

### Google Colab

Upload the repo zip to *My Drive*, add your key as a Colab secret (or paste it when asked), then run:

```python
from google.colab import drive; drive.mount('/content/drive')
!unzip -qo "/content/drive/MyDrive/egypt-travel-agentic-rag.zip" -d /content
%cd /content/egypt-travel-agentic-rag
!pip install -q -r requirements.txt
from getpass import getpass
open(".env", "w").write(f"LLM_PROVIDER=groq\nGROQ_API_KEY={getpass('Groq key: ')}\nVECTOR_STORE=memory\n")

import subprocess, time, re
subprocess.Popen("nohup streamlit run app/streamlit_app.py --server.port 8501 --server.headless true > st.log 2>&1 &", shell=True)
!wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cloudflared && chmod +x cloudflared
subprocess.Popen("nohup ./cloudflared tunnel --protocol http2 --url http://localhost:8501 > cf.log 2>&1 &", shell=True)
for _ in range(30):
    time.sleep(2)
    m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", open("cf.log").read())
    if m: print("Open:", m.group(0)); break
```

Run only one copy of the app at a time. To restart, first stop it with `!pkill -f "streamlit run"; pkill -f cloudflared`.

### The app

| Page | What it shows |
|---|---|
| Overview | Start a trip, popular destinations, saved trips |
| Explore Egypt | The 55-site catalog with filters and a map; add sights to a trip |
| Plan my trip | Trip form (dates set the length; budget shows which styles fit) → clarification pause → review pause |
| Travel assistant | Chat with a route chip and a "How the agent got here" trace on every answer |
| My itineraries | Approved trips: open, duplicate, download as Markdown, delete |
| Agent insights | Per run: route, retrieval grades, rewrites, plan repairs, review status, latency |

| ![Plan review](docs/screenshots/4_plan_review.png) | ![Travel assistant](docs/screenshots/6_assistant.png) |
|---|---|
| ![Agent insights](docs/screenshots/8_insights.png) | ![Overview](docs/screenshots/1_overview.png) |

*Screenshots taken in offline demo mode (`LLM_PROVIDER=mock`).*

### Optional: PEFT router

```bash
pip install -r requirements-peft.txt
python scripts/train_lora_router.py --epochs 8     # ~1–3 min on a Colab T4 GPU, ~5–10 min on CPU
# then set ROUTER_BACKEND=hybrid in .env, or choose it in the app sidebar
```

The hybrid router uses the LoRA prediction when its confidence is at least 0.80, and the LLM otherwise (always for short follow-ups that need the chat history).

---

## 4. Sample queries: one per branch and both HITL pauses

Type these in **Travel assistant** (the suggestion chips under the chat cover several). Open "How the agent got here" under each answer, or the **Agent insights** page, to see the path.

| Branch | Query | Path in the trace |
|---|---|---|
| General chat | `Hi! What can you help me with?` | router → general_chat → finalize (no retrieval) |
| Out of scope | `Can you plan a 5-day trip to Istanbul for me?` | router → out_of_scope → polite refusal |
| Facts lookup (catalog) | `How much does it cost to visit Abu Simbel?` | router → facts_lookup → generate_answer → grade_answer |
| Facts lookup, no match | `What time does the Cairo Opera House open?` | if routed to the catalog and no site matches: facts_lookup → retrieve → grade_documents → generate_answer |
| Guide Q&A, simple | `What is the best time of year to visit Luxor?` | retrieve (k = 4) → grade_documents → generate_answer → grade_answer |
| Guide Q&A, complex | `How many days should I spend in Luxor, and what should I see on each bank of the Nile?` | retrieve (k = 8) → grade_documents → generate_answer → grade_answer |
| Follow-up (memory) | after the Luxor question: `And how long do I need at Karnak?` | router reads the chat history → facts_lookup |
| Self-correction: rewrite | `That temple near the Sudan border where the sun lights the statues twice a year: how do I get there?` | grade_documents finds too few relevant → rewrite_query ("Abu Simbel …") → retrieve again |
| **HITL pause 1:** clarification | `Plan an Egypt trip for me. I love ancient history and I want to try diving.` | extract_requirements → ⏸ "How many days, and what budget?" → reply `7 days, 1000 USD, mid-range` → resumes |
| Repair loop + **HITL pause 2** | (continues from the reply above) | plan_itinerary → validate_itinerary (errors) → plan_itinerary (revision 1) → … → render_itinerary → ⏸ review |
| Revision by the traveller | at the review: `Add a sunrise balloon ride in Luxor` (Request changes) | human_review → plan_itinerary → validate_itinerary → ⏸ review again |
| Approve | click **Approve plan** | human_review → finalize; the trip appears in My itineraries |
| Budget fitting | `Plan 7 days in Cairo for 300 USD. I like history.` | the checker switches to budget style and drops costly tickets: "auto-fixed: switched to budget style …" |
| Impossible budget | `Plan 7 days in Cairo for 150 USD.` | checker error: "7 days cost at least 280 USD even in budget style … shorten the trip to 3 days"; no wasted repair calls |
| Complete request (no pause 1) | `Plan 4 days in Aswan and Luxor for 600 USD. I love history and temples.` | no clarification → plan → check → ⏸ review |

The **Plan my trip** page runs the same trip graph from a form: choose cities, dates and budget, then **Generate itinerary**. The plan uses only the cities you select.

---

## 5. Evaluation and tests

```bash
python eval/run_eval.py            # routing accuracy, latency per route, retrieval precision@k, context recall,
                                   # faithfulness, answer relevance, single-pass baseline vs agentic -> results/
python eval/run_eval.py --quick    # fewer items (free-tier rate limits)
python eval/run_eval.py --lora     # also evaluate the LoRA and hybrid routers
pytest -q                          # 24 tests, mock LLM, no API key needed (also run in CI)
```

The tests cover every branch, the loop caps, interrupt and resume, the itinerary checker (overloaded days, missing transfers, far-apart sites, chosen cities, case-insensitive city names, budget fitting, impossible budgets) and all six app pages, including a full plan → review → approve → save flow.

---

## 6. Lessons learned

- **Groq validates tool arguments strictly.** A `null` for a list field is a `400 tool_use_failed`, so every schema field is nullable and nodes normalise `None → []`.
- **Models sometimes skip the tool.** GPT-OSS models occasionally answer in plain text; `RobustStructured` asks again, up to 2 times.
- **Let code own the numbers.** Asking the planner to "respect the budget" was not enough; budget fitting, city limits and transfers are enforced in the checker.
- **Normalise names before comparing.** "cairo" vs "Cairo" once produced 4 false errors that no repair could fix.
- **Rebuild the index after changing the embedding model** (`python scripts/ingest.py`). Never delete the Chroma folder while a client has it open ("readonly database" error).
- **In Colab, install packages in one cell and restart before importing**, or a half-upgraded package (for example `yaml`) breaks imports.

---

## 7. Team

| Member | GitHub | Notebook cells | Area |
|---|---|---|---|
| Farah Mohamed | @… | 0–11 | Knowledge base, embeddings, Chroma, Groq LLM, state and initial routing |
| Rahma Hussein | @rahma_husseinn004 | 12–19 | Retrieval, document and answer grading, query rewriting, retry loops |
| Mayar Mohamed | @mayarmfathi | 20–28 | Requirement extraction, clarification, itinerary planning and validation, cost, human review, checkpointing |
| Mariam Wael | @… | 29–34 | Synthetic dataset, DistilBERT + LoRA fine-tuning, hybrid router, evaluation |

The full contribution matrix is in the project report. See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow.

> Ticket prices are approximate foreign-visitor rates and the exchange rate is fixed at 1 USD ≈ 50 EGP (`EGP_PER_USD`). Check egymonuments.gov.eg before travelling.
