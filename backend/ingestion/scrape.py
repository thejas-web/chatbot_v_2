import requests

from bs4 import BeautifulSoup
from urllib.parse import urlparse

from backend.ingestion.extract import convert_html_to_markdown


DEFAULT_TIMEOUT = 30


REMOVE_SELECTORS = [
    "header",
    "nav",
    "footer",
    "script",
    "style",
    "noscript",
    "form",
    "aside",
    "iframe",

    # Webenza global footer
    "#footer-sec-webenza",
    "#privacy-policy-footer-webenza",

    # Webenza Specialisation section
    "section.footer-what",

    # Other common noise
    ".cookie-banner",
    ".related-posts",
    ".comments",
]


def extract_clean_text(html: str) -> tuple[str, str]:
    """
    Extract clean structured Markdown and page title from HTML.
    """

    soup = BeautifulSoup(html, "lxml")

    # Extract page title.
    title_tag = soup.find("title")

    title = (
        title_tag.get_text(strip=True)
        if title_tag
        else ""
    )

    # Prefer the main page content.
    content = (
        soup.find("main")
        or soup.find("article")
        or soup.find("body")
    )

    if content is None:
        return "", title

    # Remove unwanted elements.
    for selector in REMOVE_SELECTORS:
        for tag in content.select(selector):
            tag.decompose()

    # Convert cleaned HTML into structured Markdown.
    markdown = convert_html_to_markdown(
        str(content),
        name="web_page.html",
    )

    return markdown, title


def scrape_single_url(url: str) -> dict:
    """
    Scrape one URL and return its cleaned Markdown content.
    """

    url = url.strip()

    if not url:
        raise ValueError("URL cannot be empty.")

    # Validate URL.
    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError(
            "Only HTTP and HTTPS URLs are supported."
        )

    # Fetch URL.
    response = requests.get(
        url,
        timeout=DEFAULT_TIMEOUT,
        headers={
            "User-Agent": (
                "Mozilla/5.0 "
                "(compatible; KnowledgeBaseBot/1.0)"
            )
        },
    )

    response.raise_for_status()

    # Check content type.
    content_type = (
        response.headers
        .get("content-type", "")
        .lower()
    )

    if "text/html" not in content_type:
        raise ValueError(
            f"URL did not return an HTML page. "
            f"Content-Type: {content_type}"
        )

    # Clean and convert page.
    markdown, title = extract_clean_text(
        response.text
    )

    if len(markdown.strip()) < 100:
        raise ValueError(
            "The page did not contain enough readable "
            "text to ingest."
        )

    return {
        "url": url,
        "title": title or url,
        "text": markdown,
        "char_count": len(markdown),
    }
