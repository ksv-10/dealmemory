"""Hindsight (retain / recall / reflect) + Groq wrapper for the Deal Intelligence agent."""
import json
import os
import time
from datetime import datetime

from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

from demo_data import BANK_ID, BANK_MISSION

load_dotenv()

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
_hs = None
_llm = None


def check_config() -> list[str]:
    """Return a list of missing environment variables."""
    return [k for k in ("HINDSIGHT_API_KEY", "GROQ_API_KEY") if not os.getenv(k)]


def _new_client() -> Hindsight:
    return Hindsight(
        base_url=os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"),
        api_key=os.getenv("HINDSIGHT_API_KEY"),
        timeout=60.0,
    )


class _HS:
    """Per-call Hindsight client. Streamlit reruns scripts on different threads/event loops, so a cached
    client's HTTP session breaks ('Timeout context manager should be used inside a task')."""

    def __getattr__(self, name):
        def call(*args, **kwargs):
            c = _new_client()
            try:
                return getattr(c, name)(*args, **kwargs)
            finally:
                try:
                    c.close()
                except Exception:  # noqa: BLE001
                    pass

        return call


def hs() -> _HS:
    return _HS()


def llm() -> Groq:
    global _llm
    if _llm is None:
        _llm = Groq(api_key=os.getenv("GROQ_API_KEY"))
    return _llm


def _retry(fn, retries: int = 3):
    last = None
    for i in range(retries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def chat(system: str, user: str) -> str:
    try:
        r = _retry(
            lambda: llm().chat.completions.create(
                model=MODEL,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                temperature=0.3,
            )
        )
        return r.choices[0].message.content
    except Exception as e:  # noqa: BLE001
        return f"[LLM unavailable: {e}]"


# ---------- Hindsight memory operations ----------

def ensure_bank() -> None:
    try:
        hs().create_bank(bank_id=BANK_ID, name="Deal Intelligence", mission=BANK_MISSION)
    except Exception:  # noqa: BLE001 - bank may already exist
        pass


def retain(deal_id: str, title: str, notes: str, date: str) -> None:
    _retry(
        lambda: hs().retain(
            bank_id=BANK_ID,
            content=f"[{deal_id}] {title}: {notes}",
            context=f"sales call notes for deal {deal_id}",
            timestamp=datetime.fromisoformat(date),
            document_id=f"{deal_id}-{title.split(' - ')[0].replace(' ', '').lower()}",
            retain_async=False,
        )
    )


def retain_outcome(deal_id: str, upcoming: str, outcome: str) -> None:
    """Close the learning loop: the rep's post-call result is stored as new memory."""
    retain(deal_id, f"Outcome of {upcoming}", outcome, datetime.now().date().isoformat())


def recall(query: str, max_tokens: int = 3000):
    return _retry(lambda: hs().recall(bank_id=BANK_ID, query=query, max_tokens=max_tokens, budget="mid")).results


def reflect(query: str) -> str:
    try:
        return _retry(lambda: hs().reflect(bank_id=BANK_ID, query=query, budget="low")).text
    except Exception as e:  # noqa: BLE001
        return f"[Hindsight reflect unavailable: {e}]"


def learned_tactics() -> str:
    return reflect(
        "Across this deal, which objection-handling and selling tactics WORKED and which FAILED, "
        "and for which stakeholder? Also list commitments we made that are still open or were late."
    )


def list_memories(limit: int = 50):
    try:
        res = hs().list_memories(bank_id=BANK_ID, limit=limit)
        return getattr(res, "items", res) or []
    except Exception:  # noqa: BLE001
        return []


# ---------- Briefs ----------

BRIEF_SYSTEM = (
    "You are a sales deal-intelligence agent. Write a concise pre-call brief for the rep: "
    "(1) Deal snapshot, (2) Stakeholders & what each cares about, (3) Open commitments / overdue promises, "
    "(4) Objections and competitor positioning, (5) Tactics that WORKED vs FAILED with this account, "
    "(6) Recommended game plan for the upcoming call. Be specific; cite dates/names/numbers from the context. "
    "If context is empty, say you have no history and give only generic advice. Never invent facts."
)


def brief(upcoming: str, use_memory: bool = True):
    """Returns (brief_text, recalled_memories)."""
    memories = []
    if use_memory:
        try:
            memories = recall(f"Everything about the Northwind Logistics deal relevant to: {upcoming}")
        except Exception as e:  # noqa: BLE001
            return f"[Hindsight recall failed: {e}]", []
    ctx = "\n".join(f"- {m.text}" for m in memories) or "(no prior history)"
    return chat(BRIEF_SYSTEM, f"Upcoming call: {upcoming}\n\nMemory context:\n{ctx}"), memories


# ---------- Tool-calling agent (with graceful fallback) ----------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "recall_deal_memory",
            "description": "Search Hindsight memory for facts about the deal (objections, people, promises, pricing, tactics).",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "What to look up"}},
                "required": ["query"],
            },
        },
    }
]

AGENT_SYSTEM = (
    "You are a deal-intelligence assistant for a sales rep. Always call recall_deal_memory before answering "
    "questions about the deal, then answer using only what you recalled."
)


def ask(question: str) -> str:
    """Groq function-calling over Hindsight recall. Falls back to Hindsight reflect on any tool/format error."""
    try:
        msgs = [{"role": "system", "content": AGENT_SYSTEM}, {"role": "user", "content": question}]
        for _ in range(3):
            r = _retry(lambda: llm().chat.completions.create(model=MODEL, messages=msgs, tools=TOOLS, temperature=0.2))
            m = r.choices[0].message
            if not m.tool_calls:
                return m.content or reflect(question)
            msgs.append({"role": "assistant", "content": m.content or "", "tool_calls": [t.model_dump() for t in m.tool_calls]})
            for t in m.tool_calls:
                try:
                    q = json.loads(t.function.arguments or "{}").get("query", question)
                    out = "\n".join(f"- {x.text}" for x in recall(q)) or "No memories found."
                except Exception as e:  # noqa: BLE001
                    out = f"Tool error: {e}"
                msgs.append({"role": "tool", "tool_call_id": t.id, "content": out})
        return reflect(question)
    except Exception:  # noqa: BLE001 - malformed tool calls etc.
        return reflect(question)
