"""Fetch help center articles from the Zendesk Help Center API."""

import logging
from dataclasses import dataclass

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

PAGE_SIZE = 100  # maximum allowed by the Zendesk API
REQUEST_TIMEOUT = 30  # seconds


@dataclass(frozen=True)
class Article:
    id: int
    title: str
    body_html: str
    html_url: str
    updated_at: str


def build_session() -> requests.Session:
    # retry on rate limits and transient server errors, honoring Retry-After.
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "kb-vector-sync/1.0", "Accept": "application/json"})
    return session


def fetch_articles(
    base_url: str,
    locale: str,
    max_articles: int = 0,
    session: requests.Session | None = None,
) -> list[Article]:
    """Return published articles, following pagination. max_articles=0 means no limit."""
    session = session or build_session()
    url: str | None = f"{base_url}/api/v2/help_center/{locale}/articles.json?per_page={PAGE_SIZE}"
    articles: list[Article] = []

    while url:
        response = session.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        payload = response.json()

        for item in payload.get("articles", []):
            if item.get("draft") or not item.get("body"):
                continue
            articles.append(
                Article(
                    id=item["id"],
                    title=item["title"],
                    body_html=item["body"],
                    html_url=item["html_url"],
                    updated_at=item["updated_at"],
                )
            )
            if max_articles and len(articles) >= max_articles:
                logger.info("Fetched %d articles (limit reached)", len(articles))
                return articles

        url = payload.get("next_page")

    logger.info("Fetched %d articles", len(articles))
    return articles
