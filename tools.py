from pathlib import Path

import requests
from bs4 import BeautifulSoup
from langchain.tools import tool
from pypdf import PdfReader


UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# Plain helper used by both the LangChain tool and the RAG pipeline.
# Explain: keeping this as a normal function makes it easy to call from our own code.
def scrape_url_text(url: str) -> str:
    try:
        response = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        return " ".join(text.split())[:8000]
    except Exception as error:
        return f"Could not scrape URL: {error}"


# Plain helper used by both the LangChain tool and the RAG pipeline.
# Explain: pypdf extracts text page by page from an uploaded annual report.
def read_pdf_text(pdf_path: str) -> str:
    try:
        reader = PdfReader(pdf_path)
        pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(f"\n[Page {page_number}]\n{text.strip()}")

        return "\n".join(pages)[:12000]
    except Exception as error:
        return f"Could not read PDF: {error}"


# Tool 1: scrape a web page and return clean text.
# Explain: BeautifulSoup removes HTML tags so the LLM receives readable content.
@tool
def scrape_url(url: str) -> str:
    """Scrape readable text from a financial web page URL."""
    return scrape_url_text(url)


# Tool 2: read a PDF file saved locally.
# Explain: this LangChain tool allows the PDF agent to call our PDF reader.
@tool
def read_pdf(pdf_path: str) -> str:
    """Read text from a PDF file path."""
    return read_pdf_text(pdf_path)
