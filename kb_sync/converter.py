"""Convert Zendesk article HTML into clean Markdown files."""

import copy
import re
from pathlib import Path

from bs4 import BeautifulSoup
from markdownify import markdownify

from kb_sync.scraper import Article

# tags that carry no readable content for the knowledge base.
_DROP_TAGS = ("script", "style", "noscript", "button", "form")

# roughly 400 tokens: about half of an 800-token chunk, so every chunk sees a breadcrumb.
BREADCRUMB_MIN_GAP_CHARS = 1600
_SECTION_HEADING = re.compile(r"^#{2,3} ")
MAX_REPEATED_CELL_CHARS = 120


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return slug.strip("-") or "article"


def filename_for(article: Article) -> str:
    # the id keeps names unique and stable even if two titles collide or a title changes.
    return f"{article.id}-{slugify(article.title)}.md"


def _clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(_DROP_TAGS):
        tag.decompose()

    # embedded videos cannot be read by the model, so keep them as plain links.
    for tag in soup.find_all(["iframe", "video"]):
        src = tag.get("src") or (tag.find("source") or {}).get("src")
        if src:
            link = soup.new_tag("a", href=src)
            link.string = "Embedded video"
            paragraph = soup.new_tag("p")
            paragraph.append(link)
            tag.replace_with(paragraph)
        else:
            tag.decompose()

    _replace_images(soup)
    _expand_colspans(soup)
    return str(soup)


def _replace_images(soup: BeautifulSoup) -> None:
    # keep the alt text, which describes the screenshot; the image URL is noise for retrieval.
    for img in soup.find_all("img"):
        alt = (img.get("alt") or "").strip()
        if alt:
            img.replace_with(f"(Image: {alt})")
        else:
            img.decompose()


def _expand_colspans(soup: BeautifulSoup) -> None:
    # Markdown tables have no merged cells, so repeat a short value in every column it spans.
    # long cells usually mean the table is only used for layout; repeating them adds noise.
    for cell in soup.find_all(["td", "th"], colspan=True):
        try:
            span = int(cell["colspan"])
        except ValueError:
            span = 1
        del cell["colspan"]
        if len(cell.get_text(strip=True)) > MAX_REPEATED_CELL_CHARS:
            continue
        for _ in range(span - 1):
            cell.insert_after(copy.copy(cell))


def _tidy_markdown(markdown: str) -> str:
    markdown = markdown.replace(" ", " ")
    markdown = re.sub(r"[ \t]+\n", "\n", markdown)  # trailing whitespace
    markdown = re.sub(r"\[\s*\]\([^)]*\)", "", markdown)  # links with no text
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)  # runs of blank lines
    return markdown.strip()


def html_to_markdown(html: str) -> str:
    markdown = markdownify(
        _clean_html(html),
        heading_style="ATX",
        bullets="-",
        strip=["span", "font", "u"],
    )
    return _tidy_markdown(markdown)


def add_breadcrumbs(markdown: str, title: str, url: str) -> str:
    """Repeat the article title and URL before section headings.

    The vector store splits files by token count, so chunks from the middle of a long
    article would otherwise lose the "Article URL:" line the assistant needs to cite.
    """
    breadcrumb = f"> Article: {title} | Article URL: {url}"
    lines: list[str] = []
    in_code_block = False
    chars_since_breadcrumb = 0

    for line in markdown.split("\n"):
        if line.startswith("```"):
            in_code_block = not in_code_block
        is_heading = not in_code_block and _SECTION_HEADING.match(line)
        if is_heading and chars_since_breadcrumb >= BREADCRUMB_MIN_GAP_CHARS:
            lines.extend([breadcrumb, ""])
            chars_since_breadcrumb = 0
        lines.append(line)
        chars_since_breadcrumb += len(line) + 1

    return "\n".join(lines)


def render_article(article: Article) -> str:
    # the "Article URL:" line lets the assistant cite the source, as the system prompt requires.
    header = (
        f"# {article.title}\n\n"
        f"Article URL: {article.html_url}\n"
        f"Last updated: {article.updated_at}\n"
    )
    body = add_breadcrumbs(html_to_markdown(article.body_html), article.title, article.html_url)
    return f"{header}\n{body}\n"


def write_articles(articles: list[Article], output_dir: Path) -> dict[int, Path]:
    """Write one Markdown file per article and return a map of article id to file path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[int, Path] = {}
    for article in articles:
        path = output_dir / filename_for(article)
        path.write_text(render_article(article), encoding="utf-8")
        paths[article.id] = path
    return paths
