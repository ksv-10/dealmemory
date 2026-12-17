# Why I Moved Deal History Into Hindsight

A sales agent can have every call note in its context and still miss the one promise that matters. I stopped treating memory as prompt stuffing and gave it a separate job: keep the history, retrieve what fits the next conversation, and make the evidence visible beside the answer.

## What DealMemory does

DealMemory helps a sales representative prepare for a customer call. It retains call notes in Hindsight, asks for memories relevant to the upcoming meeting, and uses those memories to produce a concise brief: stakeholders, concerns, competitor positioning, open commitments, and a suggested plan. After the call, the rep records what happened. That outcome becomes part of the same deal history.

The application is a small Streamlit interface backed by two services. Groq generates the brief and handles questions about the account. Hindsight handles persistent memory through three operations: retain, recall, and reflect. I chose [Hindsight, the open-source agent memory engine](https://github.com/vectorize-io/hindsight) rather than assembling a vector database, retrieval code, and a separate summarizer. Its [documentation](https://hindsight.vectorize.io/) is organized around the same operations the product needs. That is a useful boundary: the model reasons over a request; the memory layer decides what history is relevant. This is the practical difference between persistent [agent memory](https://vectorize.io/what-is-agent-memory) and a larger prompt.

## Keep history out of the prompt

A straightforward first version is to concatenate every CRM note and send the growing text to the model. That has two problems. It repeats old material on every request, and it treats all facts as equally relevant. A technical concern from an early call can crowd out a pricing objection that matters for today's meeting.

I wanted the request to be about the next call, not a request to summarize the whole account. The application stores each interaction with its event date and asks Hindsight to recall the parts relevant to the meeting. That gives generation a smaller, task-shaped context instead of a transcript dump.

## Retain events with their real time and identity

The write path stores a call as a timestamped document:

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

The timestamp is when the interaction happened, not when someone entered it. That distinction makes promises and follow-ups meaningful over time. A note saying "send the ROI summary by Friday" is not useful as a memory unless the system can place it in the sequence of events.

The stable `document_id` gives an edited interaction a stable identity. Saving a corrected version of the same call should update its record rather than add another copy of the same event. This is a small design choice with a large effect on memory quality: duplicate notes are not harmless when later answers depend on what the agent recalls.

Post-call outcomes go through the same retain path. I did not add a separate outcomes store. An outcome is another event about the deal, and keeping it with the original conversation lets future retrieval connect the rep's action to what happened next.

## Recall by intent, then generate

The brief flow is intentionally simple: retrieve first, then ask the language model to write from that context.

```python
def brief(upcoming: str, use_memory: bool = True):
    """Returns (brief_text, recalled_memories)."""
    memories = []
    if use_memory:
        try:
            memories = recall(f"Everything about the Northwind Logistics deal relevant to: {upcoming}")
        except Exception as e:
            return f"[Hindsight recall failed: {e}]", []
    ctx = "\n".join(f"- {m.text}" for m in memories) or "(no prior history)"
    return chat(BRIEF_SYSTEM, f"Upcoming call: {upcoming}\n\nMemory context:\n{ctx}"), memories
```

For a pricing conversation, relevant history might include the CFO's reaction to the proposed price and a competitor's quote. For a technical follow-up, it might include the IT director's integration concern and whether a previous explanation addressed it. The model does not need to infer relevance from every note; it gets the recalled material and a prompt that says not to invent facts when history is missing.

The interface includes a with/without-memory comparison. Without memory, the model can give generic advice about pricing objections. With memory, it can connect the people in the upcoming call to the account's actual conversation history. The important part is not that the second answer sounds more confident; it is that the UI shows the recalled memories next to the brief. I can inspect which facts informed the recommendation instead of guessing why the model said something.

![Side-by-side comparison of a generic brief and a Hindsight-backed brief](docs/screenshots/04_compare_after_memory.png)

![A generated brief with recalled deal memories visible](docs/screenshots/05_brief_with_recalled_memories.png)

## Reflect over outcomes, not just retrieve facts

Recall answers questions about stored events. Reflect is useful when I want a pattern across events: which objection-handling approaches worked for which stakeholder, or which promises remain open.

```python
def learned_tactics() -> str:
    return reflect(
        "Across this deal, which objection-handling and selling tactics WORKED and which FAILED, "
        "and for which stakeholder? Also list commitments we made that are still open or were late."
    )
```

A single note can say that a generic API explanation did not satisfy the IT director. A useful lesson may require comparing that interaction with later ones. Reflect lets the memory layer synthesize across the retained history without making me build and maintain a separate aggregation job.

The rep can also log a result after the call. If a revised technical walkthrough resolved the concern, that outcome is retained alongside the earlier objection. The next brief can draw from both the failure and the response. That is a modest feedback loop, not autonomous learning: the rep supplies the outcome, and the system makes it available to later retrieval.

![The memory panel and learned-tactics view](docs/screenshots/06_memory_panel_and_learned_tactics.png)

## What broke, and what I changed

Streamlit reruns scripts across threads and event loops. I initially cached the Hindsight client, but its HTTP session could remain associated with an event loop that was no longer active. The resulting timeout-context error was not an issue with memory retrieval; it was a lifecycle mismatch between the UI runtime and the client's session.

I changed the wrapper to create and close a client for each call. That is less efficient than reusing a connection, but this request path makes only a handful of service calls. If throughput becomes a problem, I would move the long-lived client into a service layer rather than forcing it into Streamlit's rerun lifecycle. I also retry transient service calls with backoff and show errors in the UI when those retries are exhausted.

The current implementation does not establish a formal accuracy improvement. I have not run a controlled evaluation, so I will not claim one. What it does make clear is the behavior: notes are retained, relevant memories are shown, and the generated brief can be compared with a no-memory answer.

## Lessons I would reuse

1. **Treat memory as a system boundary.** Keeping retention and retrieval separate from generation made the brief path easier to reason about.
2. **Ask about the next task, not the whole entity.** A call-specific query gives the memory layer a relevance signal.
3. **Preserve event time and identity.** Timestamps establish sequence; stable document IDs keep edits from turning into duplicate history.
4. **Store outcomes beside the events that led to them.** That gives future retrieval evidence about what happened after an objection or commitment.
5. **Show the evidence.** Displaying recalled memories with the generated answer makes debugging and user review concrete.

I used Hindsight because retain, recall, and reflect map cleanly to the lifecycle of a sales conversation. The useful shift was not asking the language model to remember more. It was giving the system a reliable place to put history, a focused way to retrieve it, and a visible trail from memory to answer.