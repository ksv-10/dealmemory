# Giving a Sales Agent Memory That Outlives the Prompt: Building on Hindsight

The first brief my agent wrote for a deal was confidently wrong, and the cause was not the model. I had handed it a pile of CRM notes, so it had nothing to anchor on. That sent me down a path of treating memory as its own system instead of something stuffed into a prompt.

## What it does

DealMemory is a deal-intelligence agent for sales reps. Before a call, the rep asks for a brief. The agent returns a deal snapshot, each stakeholder and what they care about, open or overdue commitments, objections and competitor positioning, which tactics worked or failed on this account, and a game plan for the call. After the call, the rep logs the outcome, and that outcome becomes memory for the next brief.

The pieces are small on purpose:

- **Streamlit UI** (`app.py`): a memory timeline, the brief view, an "ask the deal" box, and a panel that shows what is actually stored.
- **Groq** for generation, using `openai/gpt-oss-120b` by default. The model name is an environment variable, so swapping it is a one-line change.
- **Hindsight** for everything the agent remembers. This is the part I want to talk about.

I used [Hindsight, the open-source agent memory engine](https://github.com/vectorize-io/hindsight), rather than writing my own vector store plus summarizer. The [Hindsight documentation](https://hindsight.vectorize.io/) describes three operations: retain, recall and reflect. The whole agent is built on those three.

## The through-line: stop pasting history into prompts

My first version did what everyone does. Load all notes for the account, concatenate them, and ask the model for a brief. It fails in two ways.

First, it does not scale. A real enterprise deal has months of calls, emails and stakeholder changes. You hit the context limit, or you pay to resend the same history on every request.

Second, and worse, the model has no way to separate signal from noise. A throwaway comment from call one sits next to a pricing objection from call three with equal weight. The brief comes out as a summary of everything, which is not what a rep needs five minutes before a call.

What I wanted was a memory layer with a simple contract. I write facts in as they happen, and I ask for relevant facts back when I need them. That is what [agent memory](https://vectorize.io/what-is-agent-memory) is supposed to be, and it is a different thing from a bigger context window.

## One bank per deal domain, with a mission

Everything lives in a Hindsight memory bank. The bank is created with a mission statement that tells the memory layer what is worth keeping:

```python
def ensure_bank() -> None:
    try:
        hs().create_bank(bank_id=BANK_ID, name="Deal Intelligence", mission=BANK_MISSION)
    except Exception:  # bank may already exist
        pass
```

```python
BANK_MISSION = (
    "You are a sales deal-intelligence memory for an enterprise SaaS team. "
    "Track per-deal objections, competitors, stakeholders, pricing discussions, "
    "commitments, and which objection-handling tactics worked or failed."
)
```

I did not expect the mission to matter much, but it changes what the memory pulls out of a long paragraph of call notes. Without it you get generic facts. With it you get the objections, the commitments and the tactic outcomes, which are the things a rep asks about later.

## Retain: write calls in as they happen

Each call's notes go into Hindsight with a timestamp and a stable document ID:

```python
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
```

Two details here came from getting burned.

**The timestamp is the event date, not the ingestion date.** The memory layer can reason about when something happened. "Rep promised an ROI one-pager by Mar 22" is only an overdue commitment if the system knows what Mar 22 was relative to the later calls.

**The `document_id` makes retention idempotent.** Re-saving "Call 2" replaces the earlier version of that document instead of piling up near-duplicate facts. In a CRM workflow, where people edit notes after the fact, this matters more than it sounds.

The post-call outcome goes through the same path. This closes the loop:

```python
def retain_outcome(deal_id: str, upcoming: str, outcome: str) -> None:
    retain(deal_id, f"Outcome of {upcoming}", outcome, datetime.now().date().isoformat())
```

I considered a separate outcomes table. I decided against it because it would have split the truth across two stores. Outcomes are just more events about the deal, and they belong with the rest.

## Recall: retrieve before you generate

The brief path is deliberately boring. Recall first, then generate from only what came back:

```python
def brief(upcoming: str, use_memory: bool = True):
    memories = []
    if use_memory:
        memories = recall(f"Everything about the Northwind Logistics deal relevant to: {upcoming}")
    ctx = "\n".join(f"- {m.text}" for m in memories) or "(no prior history)"
    return chat(BRIEF_SYSTEM, f"Upcoming call: {upcoming}\n\nMemory context:\n{ctx}"), memories
```

The query is the upcoming call, not the deal. That is the whole trick. A pricing call with a CFO pulls back price objections and competitor quotes. A technical follow-up pulls back the integration concerns. The same bank answers both, and the brief changes accordingly.

The system prompt ends with "If context is empty, say you have no history and give only generic advice. Never invent facts." I keep a UI toggle that runs the same request with and without memory. Reading the two outputs side by side is the quickest way to see what memory adds. Without it you get generic advice about handling pricing objections. With it you get something close to: your champion wanted ROI numbers, you promised a one-pager, and the CFO who is now in the room is the price-sensitive one.

I'll stop short of claiming a measured quality improvement. I have not run a rigorous evaluation, and I would not trust one that I wrote myself. What I can say is that the behavior is inspectable. The recalled memories are returned with the brief and shown next to it, so a rep can see exactly which facts the agent used.

## Reflect: the part I did not expect to like

Recall gives you facts. Reflect gives you patterns. The "what has the agent learned" feature is one call:

```python
def learned_tactics() -> str:
    return reflect(
        "Across this deal, which objection-handling and selling tactics WORKED and which FAILED, "
        "and for which stakeholder? Also list commitments we made that are still open or were late."
    )
```

A fact like "generic API explanation did not work on the IT director" is recall material. A statement like "technical objections from IT respond to specifics, not general API claims" needs synthesis across several calls. Reflect does that synthesis inside the memory layer, so I did not have to write my own aggregation job. It is also useful as a fallback. If the Groq tool-calling loop returns something malformed, the agent falls back to reflect instead of surfacing an error.

## Tool calling, with a safety net

The "ask the deal" box uses Groq function calling with a single tool, `recall_deal_memory`. The system prompt requires a recall before any answer. The loop is capped at three rounds:

```python
for _ in range(3):
    r = _retry(lambda: llm().chat.completions.create(model=MODEL, messages=msgs, tools=TOOLS, temperature=0.2))
    m = r.choices[0].message
    if not m.tool_calls:
        return m.content or reflect(question)
    ...
return reflect(question)
```

Any exception, including malformed tool-call arguments, drops to `reflect(question)`. A tool-calling model will occasionally produce bad JSON, and I would rather return a slightly less specific answer than a stack trace.

## What was painful

**Streamlit and async clients do not get along.** Streamlit reruns your script on different threads and event loops. A cached Hindsight client kept its HTTP session bound to a dead loop, and I got `Timeout context manager should be used inside a task`. The fix is ugly but reliable: a thin wrapper that builds a fresh client per call and closes it afterward.

```python
class _HS:
    def __getattr__(self, name):
        def call(*args, **kwargs):
            c = _new_client()
            try:
                return getattr(c, name)(*args, **kwargs)
            finally:
                c.close()
        return call
```

It costs a connection per call. For this workload, a handful of calls per user action, that is fine. If call volume grows, the right move is to take Streamlit out of the request path, not to fight its threading model.

**Retries are not optional.** Both Groq and the memory service will occasionally time out. A small backoff wrapper (three tries, 1.5s, 3s, 4.5s) removed most of the flakiness. Anything that still fails is reported in the UI with the underlying error, not swallowed.

## Lessons

1. **Memory is a system, not a prompt section.** Once I treated retention and retrieval as their own layer, the agent code shrank. The brief function is about ten lines.
2. **Query by intent, not by entity.** "Everything about this deal relevant to the upcoming call" returns different, better context than "everything about this deal."
3. **Store outcomes next to events.** A rep logging what happened after the call is the cheapest source of labeled signal you will ever get. Put it in the same store so the next recall sees it.
4. **Make recalled context visible.** Showing the memories beside the generated output turned debugging from guessing into reading. It also builds trust with users, because they can check the agent's work.
5. **Always have a degraded path.** Tool calls fail, services time out. A fallback to reflect kept the app useful during every failure I hit.

If you are building anything where an agent has to be better on the tenth interaction than on the first, I would start with the memory layer and add the model on top. The [Hindsight repository](https://github.com/vectorize-io/hindsight) is a reasonable place to begin, and the three operations map directly to the workflow above.
