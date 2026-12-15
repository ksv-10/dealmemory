"""Drive the Streamlit app through the demo flow and save screenshots to docs/screenshots.
Usage: start the app (streamlit run app.py --server.port 8502 --server.headless true), then
python scripts/screenshots.py"""
import os
import sys

from playwright.sync_api import sync_playwright

URL = os.getenv("APP_URL", "http://localhost:8502")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)


def wait_idle(page, extra=1500, done_text=None):
    page.wait_for_timeout(extra)
    if done_text:
        page.get_by_text(done_text).first.wait_for(timeout=180_000)
    page.wait_for_function(
        "() => !document.querySelector('[data-testid=\"stStatusWidget\"]') && !document.querySelector('.stSpinner')",
        timeout=180_000,
    )
    page.wait_for_timeout(700)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name), full_page=True)
    print("saved", name)


with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1500, "height": 1000})
    page.goto(URL)
    page.get_by_text("DealMemory").first.wait_for(timeout=60_000)
    wait_idle(page)
    shot(page, "01_home_empty_memory.png")

    page.get_by_role("button", name="Compare: without vs with memory").click()
    wait_idle(page, 3000)
    shot(page, "02_compare_before_retaining.png")

    for i in range(5):
        page.get_by_role("button", name="Retain:").first.click()
        wait_idle(page, 2500)
    shot(page, "03_all_calls_retained.png")

    page.get_by_role("button", name="Compare: without vs with memory").click()
    wait_idle(page, 3000)
    shot(page, "04_compare_after_memory.png")

    page.get_by_role("button", name="Generate brief (with memory)").click()
    wait_idle(page, 3000)
    page.get_by_text("memories recalled from Hindsight").first.click()
    wait_idle(page, 1000)
    shot(page, "05_brief_with_recalled_memories.png")

    page.get_by_role("button", name="Show stored memories").click()
    wait_idle(page, 2000)
    page.get_by_role("button", name="What has the agent learned?").click()
    wait_idle(page, 3000)
    shot(page, "06_memory_panel_and_learned_tactics.png")

    page.get_by_label("e.g. Which tactics worked on Dana?").fill("Which tactics worked on Dana, and what did we promise and miss?")
    page.keyboard.press("Enter")
    page.wait_for_timeout(1500)
    wait_idle(page, 3000)
    page.mouse.wheel(0, 5000)
    page.wait_for_timeout(800)
    shot(page, "07_ask_the_deal.png")
    b.close()
sys.exit(0)
