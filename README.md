# DealMemory - Deal Intelligence Agent
*Hackathon: AI Agents That Learn Using Hindsight*

Sales reps waste hours re-reading CRM notes before every call. **DealMemory** retains every interaction in **Hindsight** and produces a pre-call brief that gets sharper with each call: overdue promises, stakeholder concerns, competitor moves, and which tactics worked or failed on *this* account.

## How Hindsight memory is used (core of the product)
| Hindsight op | Where | Purpose |
|---|---|---|
| `create_bank` (with mission) | `agent.ensure_bank` | One memory bank scoped to deal intelligence |
| `retain` | `agent.retain`, `agent.retain_outcome` | Each call's notes and the rep's post-call outcomes become memory, with timestamps and a per-call `document_id` (idempotent) |
| `recall` | `agent.brief`, tool `recall_deal_memory` | Pulls only relevant memories before the LLM writes a brief or answers |
| `reflect` | `agent.learned_tactics`, `agent.ask` fallback | Synthesizes patterns: which tactics worked/failed per stakeholder, open commitments |
| `list_memories` | Memory panel | Makes stored memory visible to the user |

**Learning loop:** call -> retain notes -> brief (recall) -> rep logs outcome -> retain outcome -> next brief is better.
**Before/after:** the "Compare" button shows the same request with no memory (generic) vs Hindsight memory (specific).

## Robustness
- Retries with backoff on Groq/Hindsight calls; clear UI errors if keys are missing or APIs fail.
- Groq function-calling (`recall_deal_memory`); any malformed tool call falls back to Hindsight `reflect`.

## Screenshots
| Without vs with memory | Brief + recalled memories |
|---|---|
| ![compare](docs/screenshots/04_compare_after_memory.png) | ![brief](docs/screenshots/05_brief_with_recalled_memories.png) |
| ![learned](docs/screenshots/06_memory_panel_and_learned_tactics.png) | ![ask](docs/screenshots/07_ask_the_deal.png) |

## Built with Band AI desktop
Development was coordinated with **Band AI desktop** (https://www.band.ai), which ran our coding agents on this repo. *(Add your Band screenshot here: `docs/band.png`.)*

## Files
`app.py` Streamlit UI | `agent.py` Hindsight+Groq logic | `demo_data.py` synthetic Northwind Logistics deal | `docs/` demo script and content drafts

## Run
```
pip install -r requirements.txt
copy .env.example .env   # add HINDSIGHT_API_KEY and GROQ_API_KEY (promo code MEMHACK1218)
streamlit run app.py
```
