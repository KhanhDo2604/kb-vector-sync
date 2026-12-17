"""End-to-end tests of one sync run with the scraper and vector store replaced by fakes."""

from dataclasses import replace
from pathlib import Path

import pytest

import main
from kb_sync.config import Settings
from kb_sync.converter import render_article
from kb_sync.delta import content_hash
from kb_sync.scraper import Article
from kb_sync.uploader import RemoteFile


def make_article(article_id: int, body: str = "<p>body</p>") -> Article:
    return Article(article_id, f"Article {article_id}", body, f"https://x/{article_id}", "2026-01-01T00:00:00Z")


class FakeUploader:
    """Stands in for VectorStoreUploader and records every call."""

    # set by each test: what the store already holds, and which uploads should fail.
    remote: dict[int, RemoteFile] = {}
    failing_ids: set[int] = set()

    def __init__(self, *args, **kwargs) -> None:
        self.vector_store_id = "vs_test"
        self.uploaded: list[int] = []
        self.deleted: list[str] = []
        # main.run creates the uploader itself, so keep a handle for the assertions.
        FakeUploader.instance = self

    def list_files(self) -> dict[int, RemoteFile]:
        return dict(self.remote)

    def upload(self, path: Path, article_id: int, digest: str) -> str:
        if article_id in self.failing_ids:
            raise RuntimeError("upload failed")
        self.uploaded.append(article_id)
        return f"new-{article_id}"

    def delete(self, file_id: str) -> None:
        self.deleted.append(file_id)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        openai_api_key="test",
        vector_store_id="vs_test",
        zendesk_base_url="https://x",
        locale="en-us",
        max_articles=0,
        output_dir=tmp_path / "articles",
        chunk_size_tokens=800,
        chunk_overlap_tokens=400,
        upload_workers=4,
        github_token=None,
        gist_id=None,
    )


@pytest.fixture
def articles(monkeypatch) -> list[Article]:
    # replace the network-facing pieces of main with fakes for the duration of one test.
    items = [make_article(1), make_article(2), make_article(3)]
    monkeypatch.setattr(main, "fetch_articles", lambda *args: items)
    monkeypatch.setattr(main, "VectorStoreUploader", FakeUploader)
    FakeUploader.failing_ids = set()
    return items


def test_run_adds_updates_skips_and_removes(settings, articles):
    FakeUploader.remote = {
        1: RemoteFile("f1", content_hash(render_article(articles[0]))),  # unchanged
        2: RemoteFile("f2", "outdated"),  # changed
        9: RemoteFile("f9", "whatever"),  # no longer published
    }
    summary = main.run(settings)

    assert (summary["added"], summary["updated"], summary["skipped"], summary["removed"]) == (1, 1, 1, 1)
    assert sorted(FakeUploader.instance.uploaded) == [2, 3]
    assert sorted(FakeUploader.instance.deleted) == ["f2", "f9"]
    assert summary["store_files"] == 3


# with MAX_ARTICLES set, unseen articles may still be published, so nothing may be deleted.
def test_capped_run_never_deletes(settings, articles):
    FakeUploader.remote = {9: RemoteFile("f9", "whatever")}
    summary = main.run(replace(settings, max_articles=3))

    assert summary["removed"] == 0
    assert FakeUploader.instance.deleted == []


# one bad file must not stop the run; the next run retries it because its hash still differs.
def test_failed_upload_is_counted_and_others_continue(settings, articles):
    FakeUploader.remote = {}
    FakeUploader.failing_ids = {2}
    summary = main.run(settings)

    assert summary["failed"] == 1
    assert summary["added"] == 2
    assert sorted(FakeUploader.instance.uploaded) == [1, 3]
