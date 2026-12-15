import streamlit as st

import agent
from demo_data import DEAL_ID, INTERACTIONS, REP, UPCOMING

st.set_page_config(page_title="DealMemory", page_icon="🧠", layout="wide")
st.title("🧠 DealMemory - Deal Intelligence Agent")
st.caption(f"Powered by Hindsight memory | Rep: {REP} | Deal: Northwind Logistics (FleetSync Pro)")

missing = agent.check_config()
if missing:
    st.error(f"Missing in .env: {', '.join(missing)}. Copy .env.example to .env and add your keys.")
    st.stop()

st.session_state.setdefault("briefs", {})
if "n" not in st.session_state:
    st.session_state.n = 0
    try:
        agent.ensure_bank()
    except Exception as e:  # noqa: BLE001
        st.error(f"Cannot reach Hindsight: {e}")
        st.stop()

n = st.session_state.n
left, right = st.columns([2, 1])

with right:
    st.subheader("Memory timeline")
    st.progress(n / len(INTERACTIONS), text=f"{n}/{len(INTERACTIONS)} interactions in memory")
    for i, it in enumerate(INTERACTIONS):
        st.write(("✅ " if i < n else "⬜ ") + it["title"])
    if n < len(INTERACTIONS):
        nxt = INTERACTIONS[n]
        if st.button(f"Retain: {nxt['title']}", use_container_width=True):
            try:
                with st.spinner("Retaining into Hindsight..."):
                    agent.retain(DEAL_ID, nxt["title"], nxt["notes"], nxt["date"])
                st.session_state.n += 1
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(f"Retain failed: {e}")
        with st.expander("Preview notes"):
            st.write(nxt["notes"])
    else:
        st.success("All calls retained.")

    st.divider()
    st.subheader("🧠 Memory panel")
    if st.button("Show stored memories", use_container_width=True):
        mems = agent.list_memories()
        st.caption(f"{len(mems)} memories in Hindsight")
        for m in mems[:30]:
            st.write("- " + (getattr(m, "text", None) or str(m)))
    if st.button("What has the agent learned?", use_container_width=True):
        with st.spinner("Reflecting over memory..."):
            st.info(agent.learned_tactics())

with left:
    st.subheader(f"Pre-call brief: {UPCOMING}")
    c1, c2 = st.columns(2)
    if c1.button("Generate brief (with memory)", type="primary"):
        with st.spinner("Recalling and writing brief..."):
            text, mems = agent.brief(UPCOMING, True)
        st.session_state.briefs[n] = (text, mems)
    if c2.button("Compare: without vs with memory"):
        with st.spinner("Generating both briefs..."):
            plain, _ = agent.brief(UPCOMING, False)
            mem, mems = agent.brief(UPCOMING, True)
        a, b = st.columns(2)
        a.markdown("#### ❌ Without memory")
        a.markdown(plain)
        b.markdown(f"#### ✅ With Hindsight memory ({len(mems)} recalled)")
        b.markdown(mem)

    if n in st.session_state.briefs:
        text, mems = st.session_state.briefs[n]
        st.markdown(f"##### Brief after {n} retained call(s)")
        st.markdown(text)
        if mems:
            with st.expander(f"🧠 {len(mems)} memories recalled from Hindsight"):
                for m in mems:
                    st.write(f"- {m.text}")

    st.divider()
    st.subheader("Log call outcome (closes the learning loop)")
    outcome = st.text_area("What happened on the call? Which tactics worked?", height=90)
    if st.button("Retain outcome") and outcome.strip():
        try:
            agent.retain_outcome(DEAL_ID, UPCOMING, outcome.strip())
            st.success("Outcome retained. The next brief will use it.")
        except Exception as e:  # noqa: BLE001
            st.error(f"Retain failed: {e}")

    st.divider()
    st.subheader("Ask the deal (Groq tool-calling over Hindsight recall)")
    q = st.text_input("e.g. Which tactics worked on Dana? What did we promise and miss?")
    if q:
        with st.spinner("Thinking..."):
            st.markdown(agent.ask(q))
