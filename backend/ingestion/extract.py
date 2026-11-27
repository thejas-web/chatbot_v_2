
from pathlib import Path

from bs4 import BeautifulSoup
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter


SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
    ".html",
    ".htm",
    ".pdf",
    ".docx",
}

# Reuse one converter across documents.
converter = DocumentConverter()


def convert_html_to_markdown(
    html: str,
    name: str = "document.html",
) -> str:
    """
    Convert HTML content into structured Markdown using Docling.
    """

    result = converter.convert_string(
        content=html,
        format=InputFormat.HTML,
        name=name,
    )

    return result.document.export_to_markdown().strip()


def extract_text_from_file(file_path: str) -> str:
    """
    Extract document content as Markdown.

    TXT and Markdown files are read directly.
    PDF, DOCX and HTML files are processed using Docling.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {extension}. "
            f"Supported types: "
            f"{', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    # TXT and Markdown can be read directly.
    if extension in {".txt", ".md"}:
        return path.read_text(
            encoding="utf-8",
            errors="replace",
        ).strip()

    # PDF and DOCX: let Docling handle the document layout.
    if extension in {".pdf", ".docx"}:

        result = converter.convert(str(path))

        return result.document.export_to_markdown().strip()

    # HTML: remove common unwanted elements first.
    if extension in {".html", ".htm"}:

        html = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        soup = BeautifulSoup(html, "lxml")

        for tag in soup(
            [
                "script",
                "style",
                "noscript",
                "nav",
                "footer",
                "header",
                "form",
                "iframe",
            ]
        ):
            tag.decompose()

        return convert_html_to_markdown(
            str(soup),
            name=path.name,
        )

    raise ValueError(
        f"Unsupported file type: {extension}"
    )
