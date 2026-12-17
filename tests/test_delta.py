"""Tests for deciding which articles to add, update, skip or remove."""

from kb_sync.delta import content_hash, plan_sync
from kb_sync.uploader import RemoteFile


def test_content_hash_is_stable_and_sensitive():
    assert content_hash("abc") == content_hash("abc")
    assert content_hash("abc") != content_hash("abd")


def test_plan_sync_sorts_articles_into_buckets():
    # local: what was just scraped; remote: what the vector store already holds.
    local = {1: "same", 2: "new-version", 3: "brand-new"}
    remote = {
        1: RemoteFile(file_id="f1", content_hash="same"),  # unchanged -> skipped
        2: RemoteFile(file_id="f2", content_hash="old-version"),  # changed -> updated
        9: RemoteFile(file_id="f9", content_hash="gone"),  # not scraped anymore -> removed
    }  # article 3 is missing here -> added
    plan = plan_sync(local, remote)
    assert plan.added == [3]
    assert plan.updated == [2]
    assert plan.skipped == [1]
    assert plan.removed == [9]


# the first run, or a run against a new vector store.
def test_plan_sync_on_empty_store_adds_everything():
    plan = plan_sync({2: "b", 1: "a"}, {})
    assert plan.added == [1, 2]
    assert plan.updated == plan.skipped == plan.removed == []
