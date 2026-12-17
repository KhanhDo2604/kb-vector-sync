"""Publish the result of a run to a GitHub Gist so it can be viewed without platform access."""

import logging

import requests

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"
REQUEST_TIMEOUT = 30  # seconds


def publish_to_gist(token: str, gist_id: str, files: dict[str, str]) -> str:
    """Replace the given files in an existing gist and return its public URL.

    Every update becomes a new gist revision, so the revision list doubles as run history.
    """
    response = requests.patch(
        f"{GITHUB_API}/gists/{gist_id}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        json={"files": {name: {"content": content} for name, content in files.items()}},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()["html_url"]
