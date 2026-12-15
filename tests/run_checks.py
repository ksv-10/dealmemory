"""Live integration checks for Hindsight + Groq. Run: python tests/run_checks.py
Uses a throwaway memory bank so demo data is untouched. Never prints secrets."""
import os
import sys
import time
import uuid

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agent  # noqa: E402
from demo_data import DEAL_ID, INTERACTIONS  # noqa: E402

agent.BANK_ID = f"test-{uuid.uuid4().hex[:8]}"
RESULTS = []


def check(name, fn):
    t = time.time()
    try:
        detail = fn()
        RESULTS.append((name, "PASS", f"{time.time() - t:.1f}s", str(detail)[:90].replace("\n", " ")))
    except Exception as e:  # noqa: BLE001
        RESULTS.append((name, "FAIL", f"{time.time() - t:.1f}s", f"{type(e).__name__}: {str(e)[:90]}"))


def t_config():
    missing = agent.check_config()
    assert not missing, f"missing {missing}"
    return "both keys present"


def t_groq():
    out = agent.chat("Reply with one word.", "Say OK")
    assert not out.startswith("[LLM unavailable"), out
    return out


def t_bank():
    agent.hs().create_bank(bank_id=agent.BANK_ID, name="test", mission=agent.BANK_MISSION)
    return agent.BANK_ID


def t_retain():
    for it in INTERACTIONS[:2]:
        agent.retain(DEAL_ID, it["title"], it["notes"], it["date"])
    return "retained 2 calls"


def t_recall():
    for _ in range(6):  # allow indexing to settle
        res = agent.recall("What objection did Dana raise?")
        if res:
            return f"{len(res)} memories, top: {res[0].text[:50]}"
        time.sleep(3)
    raise AssertionError("no memories recalled")


def t_reflect():
    out = agent.reflect("Which tactics failed with Dana?")
    assert out and not out.startswith("[Hindsight"), out
    return out


def t_brief_with_memory():
    text, mems = agent.brief("Call 3 pricing call", True)
    assert mems and not text.startswith("["), text
    assert any(k in text for k in ("Dana", "Marcus", "Oracle", "RouteWise")), "brief not grounded in memory"
    return f"{len(mems)} memories, grounded"


def t_brief_without_memory():
    text, mems = agent.brief("Call 3 pricing call", False)
    assert not mems and not text.startswith("["), text
    return "generic brief, 0 memories"


def t_outcome_learning():
    agent.retain_outcome(DEAL_ID, "Call 3", "Helen Brandt agreed to a 3-year TCO review and wants a 2-year option.")
    for _ in range(6):
        if any("2-year" in m.text or "Helen" in m.text for m in agent.recall("What does Helen want?")):
            return "outcome recalled"
        time.sleep(3)
    raise AssertionError("outcome not recalled")


def t_tool_calling():
    out = agent.ask("What did Dana object to?")
    assert out and not out.startswith("["), out
    return out


def t_missing_key_handled():
    saved = os.environ.pop("GROQ_API_KEY", None)
    try:
        assert "GROQ_API_KEY" in agent.check_config()
    finally:
        if saved:
            os.environ["GROQ_API_KEY"] = saved
    return "reports missing key"


def t_cleanup():
    try:
        agent.hs().delete_bank(bank_id=agent.BANK_ID)
        return "test bank deleted"
    except Exception as e:  # noqa: BLE001
        return f"cleanup skipped ({type(e).__name__})"


for n, f in [
    ("Config keys present", t_config),
    ("Groq chat", t_groq),
    ("Hindsight create_bank", t_bank),
    ("Hindsight retain", t_retain),
    ("Hindsight recall", t_recall),
    ("Hindsight reflect", t_reflect),
    ("Brief WITH memory", t_brief_with_memory),
    ("Brief WITHOUT memory", t_brief_without_memory),
    ("Outcome retained + recalled", t_outcome_learning),
    ("Groq tool-calling agent", t_tool_calling),
    ("Missing-key handling", t_missing_key_handled),
    ("Cleanup", t_cleanup),
]:
    check(n, f)

print(f"\n{'TEST':32} {'RESULT':6} {'TIME':6} DETAIL")
for r in RESULTS:
    print(f"{r[0]:32} {r[1]:6} {r[2]:6} {r[3]}")
failed = [r for r in RESULTS if r[1] == "FAIL"]
print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
sys.exit(1 if failed else 0)
