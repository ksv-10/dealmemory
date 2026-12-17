# DealMemory: 3-minute video script

Target runtime: about 3 minutes. Screen-record at 1080p or higher. Close notifications and enlarge the browser/editor text before recording. Use the actual Streamlit app (`streamlit run app.py`) with API keys configured; do not show secrets.

## 0:00–0:25 — Intro
**Show:** App home screen and the upcoming-call brief.

“Hi, I’m [your name]. I built DealMemory, a sales-call preparation assistant that uses Hindsight to retain deal history and recall the parts relevant to the next conversation. The question I wanted to solve was simple: how can a rep prepare without rereading every note from the beginning?”

## 0:25–0:50 — The problem
**Show:** Click “Compare: without vs with memory” before retaining calls, or show the no-memory side of the comparison.

“Without useful history, the model can only give generic advice. It doesn’t know which stakeholder raised the concern, what we promised, or whether the last explanation worked. Adding every note to the prompt is not a good long-term answer: it repeats irrelevant context and makes the model sort the whole account history itself.”

## 0:50–2:30 — Live walkthrough
**Show:** In the Memory timeline, retain the first interaction, then the remaining call notes one at a time. Narrate that each write includes the interaction date and a stable document ID. Avoid showing any API key or environment file.

“Each interaction is retained in Hindsight with its real event date. That matters for promises: the system needs to know when a commitment was made, not just when someone typed it in. The stable document ID gives an edited call a stable identity instead of adding another copy.”

**Show:** Click “Compare: without vs with memory.” Point to the memory-backed side and then expand the recalled memories.

“Now the same upcoming call has a different context. Hindsight recalls the facts relevant to the meeting; Groq writes the brief from those facts. The interface shows the memories used, so I can inspect why the brief mentions a stakeholder concern or competitor quote.”

**Show:** Open “Show stored memories” and “What has the agent learned?”

“Recall brings back specific events. Reflect is for a question across events: which tactics worked or failed for a stakeholder, and which commitments are still open? That keeps the application from needing a separate hand-built summary table.”

**Show:** Enter a short outcome in “Log call outcome,” click “Retain outcome,” then generate or compare the brief again.

“After the conversation, the rep logs what happened. That outcome goes into the same memory bank, beside the original notes. Later retrieval can use both the objection and what resolved it. It is a human-supplied feedback loop, not a claim that the model trains itself.”

## 2:30–3:00 — Takeaway
**Show:** Return to the generated brief and its recalled-memory expander.

“My main takeaway is that an agent doesn’t need a longer prompt to get better at a repeated task. It needs a memory layer with clear write, retrieval, and synthesis operations—and a way for people to inspect the evidence. In this project, Hindsight gave me that boundary. Thanks for watching.”

## Recording checks

- Use a real interaction in the app; do not stage an API key on screen.
- If external services are unavailable, record the UI and narrate the intended steps without claiming the live call succeeded.
- Keep the recalled-memory panel visible long enough to read one or two entries.