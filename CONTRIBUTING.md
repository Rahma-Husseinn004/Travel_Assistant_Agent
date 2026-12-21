# Contributing & team workflow

The course grades the **commit history and pull requests**, with roughly equal contributions from every member. These rules make that easy to show.

## Workflow
1. `main` is protected: no direct pushes. Every change goes through a pull request (PR).
2. Name branches `<area>/<short-topic>`, e.g. `ingestion/chunk-headers` or `ui/review-buttons`.
3. Keep commits small, and write each message as a [Conventional Commit](https://www.conventionalcommits.org/):
   `feat(graph): add answer groundedness loop`, `fix(tools): treat None interests as []`, `docs: add HITL diagram`.
4. Every PR uses the template, links its issue, gets **one review from another member**, and must pass CI (`ruff` + `pytest`).
5. Use your own git identity (`git config user.name/user.email`) so contributions are attributed correctly.

## Ownership split (4 members)
Each person owns a vertical slice. Each slice has its own code, tests, docs and a report section.

| Member | Code (PRs) | Tests | Report section |
|---|---|---|---|
| **A: Data & evaluation** | `data/`, `ingestion/`, `catalog.py`, `eval/` | `test_itinerary_checks.py` (data parts) | §2 Problem & domain, §5 Evaluation |
| **B: Routing & Q&A loop** | `graph/state.py`, `schemas.py`, router + Q&A nodes, `edges.py`, `prompts.py` | `test_graph.py` (Q&A branches) | §3 Architecture & LangGraph workflow |
| **C: Planner & HITL** | trip-planning nodes, `tools/itinerary_checks.py`, interrupts, `builder.py` checkpointer | `test_graph.py` (trip/HITL), `test_itinerary_checks.py` | §4 Technical challenges |
| **D: UI, PEFT & DevOps** | `app/`, `peft_router/`, `scripts/`, CI, README | `test_ui.py`, `test_llm.py` | §6 Limitations & future work, screenshots |

**3-member team:** merge A into the others. B takes `eval/`, C takes `data/` and `ingestion/`, and D keeps the rest.

## Suggested PR sequence (≈ 3-4 PRs per person)
1. A: data files + ingestion → B: state & schemas → C: itinerary checks + tests → D: config, providers, CI
2. B: router + Q&A nodes and edges → C: planner nodes + HITL interrupts → D: Streamlit chat + trace
3. A: evaluation datasets + runner → C: repair loop tuning → D: review panel + workflow graph → B: prompts polish
4. D: PEFT router → A: run the evaluation and commit `results/` → everyone: README and report sections

## Local checks before opening a PR
```bash
pip install -r requirements-dev.txt
ruff check src app eval scripts tests
LLM_PROVIDER=mock pytest -q
```
