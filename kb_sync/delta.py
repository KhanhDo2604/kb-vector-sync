"""Decide which articles need to be uploaded, replaced or left alone."""

import hashlib
from dataclasses import dataclass, field

from kb_sync.uploader import RemoteFile


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class SyncPlan:
    added: list[int] = field(default_factory=list)
    updated: list[int] = field(default_factory=list)
    skipped: list[int] = field(default_factory=list)
    removed: list[int] = field(default_factory=list)


def plan_sync(local_hashes: dict[int, str], remote: dict[int, RemoteFile]) -> SyncPlan:
    """Compare freshly scraped articles with what the vector store already holds."""
    plan = SyncPlan()
    for article_id, digest in sorted(local_hashes.items()):
        existing = remote.get(article_id)
        if existing is None:
            plan.added.append(article_id)
        elif existing.content_hash != digest:
            plan.updated.append(article_id)
        else:
            plan.skipped.append(article_id)
    plan.removed = sorted(set(remote) - set(local_hashes))
    return plan
