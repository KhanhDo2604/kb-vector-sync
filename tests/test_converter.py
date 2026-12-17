"""Tests for HTML to Markdown conversion: what is kept, what is dropped, and the citation header."""

from kb_sync.converter import (
    BREADCRUMB_MIN_GAP_CHARS,
    add_breadcrumbs,
    filename_for,
    html_to_markdown,
    render_article,
    slugify,
)
from kb_sync.scraper import Article


def make_article(body: str = "<p>Hello</p>") -> Article:
    # a minimal article; only the body changes between tests.
    return Article(
        id=123,
        title="How to Use YouTube with OptiSigns?",
        body_html=body,
        html_url="https://support.example.com/hc/en-us/articles/123",
        updated_at="2026-01-01T00:00:00Z",
    )


def test_slugify_and_filename():
    assert slugify("How to Use YouTube with OptiSigns?") == "how-to-use-youtube-with-optisigns"
    assert slugify("!!!") == "article"
    assert filename_for(make_article()) == "123-how-to-use-youtube-with-optisigns.md"


# the task requires headings, relative links and code blocks to survive conversion.
def test_keeps_headings_links_and_code_blocks():
    html = (
        "<h2>Setup</h2>"
        '<p>See <a href="/hc/en-us/articles/456">this article</a>.</p>'
        "<pre><code>curl -s https://example.com | sh</code></pre>"
    )
    markdown = html_to_markdown(html)
    assert "## Setup" in markdown
    assert "[this article](/hc/en-us/articles/456)" in markdown
    assert "```\ncurl -s https://example.com | sh\n```" in markdown


# scripts and styling wrappers add noise to the embeddings, so only the text remains.
def test_drops_scripts_and_inline_styling():
    html = '<script>track()</script><p><span style="color:red">Plain text</span></p>'
    assert html_to_markdown(html) == "Plain text"


# image URLs are useless to the model, but alt text describes the screenshot.
def test_images_become_alt_text_or_disappear():
    html = '<p><img src="a.png" alt="Settings dialog"></p><p><img src="b.png"></p>'
    markdown = html_to_markdown(html)
    assert "(Image: Settings dialog)" in markdown
    assert "a.png" not in markdown and "b.png" not in markdown


def test_embedded_video_becomes_link():
    html = '<iframe src="https://www.youtube.com/embed/abc"></iframe>'
    assert html_to_markdown(html) == "[Embedded video](https://www.youtube.com/embed/abc)"


# Markdown has no merged cells: without repeating the value, the Promax column would be empty.
def test_short_merged_cells_are_repeated():
    html = (
        "<table><tr><th>Device</th><th>Pro</th><th>Promax</th></tr>"
        '<tr><td>SD card</td><td colspan="2">/mnt/sd</td></tr></table>'
    )
    assert "| SD card | /mnt/sd | /mnt/sd |" in html_to_markdown(html)


# long merged cells usually mean a layout table; repeating them would only duplicate text.
def test_long_merged_cells_are_not_repeated():
    long_text = " ".join(["word"] * 50)
    html = f'<table><tr><td>a</td><td>b</td></tr><tr><td colspan="2">{long_text}</td></tr></table>'
    assert html_to_markdown(html).count(long_text) == 1


# breadcrumbs keep the article URL near every chunk, but not before every heading.
def test_breadcrumbs_respect_gap_and_skip_code_blocks():
    # "## Early" comes right after the header, so it gets no breadcrumb;
    # the "##" line inside the code block is not a heading; "## Late" follows enough text to get one.
    filler = "x" * BREADCRUMB_MIN_GAP_CHARS
    markdown = "\n".join(["## Early", filler, "```", "## not a heading", "```", "## Late", "text"])
    result = add_breadcrumbs(markdown, "Title", "https://u")
    crumb = "> Article: Title | Article URL: https://u"
    assert result.count(crumb) == 1
    assert result.index(crumb) < result.index("## Late")
    assert result.index(crumb) > result.index("## not a heading")


# the assistant cites sources by copying the "Article URL:" line, so it must come first.
def test_render_article_starts_with_citation_header():
    text = render_article(make_article())
    assert text.startswith("# How to Use YouTube with OptiSigns?\n\nArticle URL: https://support.example.com")
    assert text.endswith("Hello\n")
