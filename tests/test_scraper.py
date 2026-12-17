"""Tests for fetching articles from the Zendesk Help Center API, using a fake HTTP session."""

from kb_sync.scraper import fetch_articles


class FakeResponse:
    # mimics the two methods of requests.Response that the scraper uses.
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return self._payload


class FakeSession:
    """Serves pre-built pages keyed by URL and records what was requested."""

    def __init__(self, pages: dict[str, dict]) -> None:
        self.pages = pages
        self.requested: list[str] = []

    def get(self, url: str, timeout: int) -> FakeResponse:
        self.requested.append(url)
        return FakeResponse(self.pages[url])


def article(article_id: int, **overrides) -> dict:
    # one article as the Zendesk API returns it; overrides let a test tweak single fields.
    item = {
        "id": article_id,
        "title": f"Article {article_id}",
        "body": "<p>body</p>",
        "html_url": f"https://x/{article_id}",
        "updated_at": "2026-01-01T00:00:00Z",
        "draft": False,
    }
    item.update(overrides)
    return item


FIRST = "https://x/api/v2/help_center/en-us/articles.json?per_page=100"
SECOND = "https://x/page2"


def make_session() -> FakeSession:
    # two pages: page 1 links to page 2, page 2 ends the pagination with next_page = None.
    return FakeSession(
        {
            FIRST: {"articles": [article(1), article(2, draft=True)], "next_page": SECOND},
            SECOND: {"articles": [article(3), article(4, body="")], "next_page": None},
        }
    )


def test_follows_pagination_and_skips_drafts_and_empty_bodies():
    session = make_session()
    articles = fetch_articles("https://x", "en-us", session=session)
    assert [a.id for a in articles] == [1, 3]
    assert session.requested == [FIRST, SECOND]


# with a limit of 1 the scraper must not even request the second page.
def test_max_articles_stops_early():
    session = make_session()
    articles = fetch_articles("https://x", "en-us", max_articles=1, session=session)
    assert [a.id for a in articles] == [1]
    assert session.requested == [FIRST]
