from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
from .schemas import Deck
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "templates"
ARTIFACTS = ROOT / "artifacts"
ARTIFACTS.mkdir(exist_ok=True)

env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape())

def render_deck_html(deck: Deck, theme: str = "black") -> Path:
    """Render a deck to Reveal.js HTML"""
    tpl = env.get_template("reveal.html.j2")
    html = tpl.render(deck=deck.model_dump(), theme=theme)
    out = ARTIFACTS / "deck.html"
    out.write_text(html, encoding="utf-8")
    return out

def export_pdf_from_html(html_path: Path) -> Path:
    """Export HTML deck to PDF using Playwright/Chromium"""
    pdf_path = html_path.with_suffix(".pdf")
    url = f"file://{html_path.resolve()}?print-pdf"
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        page.pdf(
            path=str(pdf_path), 
            format="A4", 
            landscape=True, 
            print_background=True
        )
        browser.close()
    return pdf_path
