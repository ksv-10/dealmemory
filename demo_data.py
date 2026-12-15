"""Synthetic but realistic deal history for the demo account (Northwind Logistics)."""

DEAL_ID = "northwind-logistics"
BANK_ID = "deal-intel-demo"
REP = "Priya Sharma"

BANK_MISSION = (
    "You are a sales deal-intelligence memory for an enterprise SaaS team. "
    "Track per-deal objections, competitors, stakeholders, pricing discussions, "
    "commitments, and which objection-handling tactics worked or failed."
)

# Each entry = one past interaction. Replayed one at a time in the demo to show the learning curve.
INTERACTIONS = [
    {
        "title": "Call 1 - Discovery (Mar 4)",
        "date": "2026-03-04",
        "notes": (
            "Discovery call with Northwind Logistics (deal: FleetSync Pro, 240 trucks, ~$86,000/yr quote range). "
            "Attendees: Marcus Lee (VP Operations, champion), Dana Ortiz (Director IT). "
            "Marcus's pain: manual dispatch costs ~14 hrs/week per dispatcher. "
            "Dana raised an integration objection: they run a legacy Oracle TMS and fear a long rollout. "
            "Competitor mentioned: RouteWise is already in the evaluation."
        ),
    },
    {
        "title": "Call 2 - Demo (Mar 18)",
        "date": "2026-03-18",
        "notes": (
            "Product demo for Marcus and Dana. Dana asked about Oracle TMS integration; rep explained the REST API in "
            "generic terms and Dana stayed skeptical (tactic: generic API explanation - did NOT work). "
            "Marcus asked for ROI numbers. Rep promised to send an ROI one-pager by Mar 22. "
            "Dana mentioned RouteWise quoted $71,000/yr, noticeably cheaper."
        ),
    },
    {
        "title": "Call 3 - Pricing (Apr 2)",
        "date": "2026-04-02",
        "notes": (
            "Pricing call. CFO Helen Brandt joined for the first time and is price-sensitive; pushed back on $86,000/yr. "
            "Rep offered a 10% discount immediately and Helen was unimpressed (tactic: early discount - did NOT work). "
            "The ROI one-pager promised on Mar 22 was sent late on Mar 29 and Marcus noted it. "
            "Helen asked for a 3-year TCO comparison versus RouteWise."
        ),
    },
    {
        "title": "Call 4 - Technical deep-dive (Apr 16)",
        "date": "2026-04-16",
        "notes": (
            "Rep brought a solutions engineer and showed a live Oracle TMS sandbox integration with a reference customer, "
            "Harbor Freight Co., which finished rollout in 5 weeks. Dana warmed up significantly "
            "(tactic: reference customer + live sandbox for integration objections - WORKED). "
            "Dana's remaining concern: data migration of 3 years of dispatch history. "
            "Marcus said internal sponsor approval is likely, budget decision sits with Helen."
        ),
    },
    {
        "title": "Call 5 - Exec alignment (Apr 30)",
        "date": "2026-04-30",
        "notes": (
            "Presented the 3-year TCO to Helen: FleetSync is 6% cheaper than RouteWise over 3 years once "
            "integration and fuel-savings are included (tactic: TCO framing over discount - WORKED, Helen engaged). "
            "Helen asked for a security questionnaire (SOC 2 report) before signing. "
            "Rep promised the SOC 2 report and data-migration plan by May 7. "
            "Procurement lead Ravi Kulkarni introduced; contract redlines expected next."
        ),
    },
]

# The upcoming call the rep needs a brief for.
UPCOMING = "Call 6 - Contract negotiation with Helen Brandt and Ravi Kulkarni (May 12)"
