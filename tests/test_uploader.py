"""Tests for chunk estimation and reading sync state back from the vector store."""

from types import SimpleNamespace

# the OpenAI SDK builds its errors on httpx2, so the test uses it to fake a 404 response.
import httpx2
import pytest
from openai import NotFoundError

from kb_sync.uploader import RemoteFile, VectorStoreUploader, estimate_chunks


def test_estimate_chunks_matches_sliding_window():
    assert estimate_chunks("hello", chunk_size=800, overlap=400) == 1
    # 2000 tokens: windows start at 0, 400, 800, 1200 -> 4 chunks.
    text = " hello" * 2000
    assert estimate_chunks(text, chunk_size=800, overlap=400) == 4


# the job keeps no local state: article ids and hashes live in the file attributes.
def test_list_files_reads_state_from_attributes():
    items = [
        SimpleNamespace(id="f1", attributes={"article_id": "123", "content_hash": "abc"}),
        SimpleNamespace(id="f2", attributes=None),  # uploaded by hand, not managed by the job
    ]
    # SimpleNamespace builds a stand-in for client.vector_stores.files.list without calling OpenAI.
    files_api = SimpleNamespace(list=lambda vector_store_id, limit: iter(items))
    client = SimpleNamespace(vector_stores=SimpleNamespace(files=files_api))

    uploader = VectorStoreUploader(client, "vs_test", chunk_size_tokens=800, chunk_overlap_tokens=400)

    assert uploader.list_files() == {123: RemoteFile(file_id="f1", content_hash="abc")}


# an empty VECTOR_STORE_ID must not create a duplicate when a store from an earlier run exists.
def test_reuses_existing_store_by_name():
    stores = [SimpleNamespace(id="vs_other", name="something-else"), SimpleNamespace(id="vs_old", name="kb-vector-sync")]

    def fail_create(**kwargs):
        raise AssertionError("must not create a new store")

    client = SimpleNamespace(vector_stores=SimpleNamespace(list=lambda limit: iter(stores), create=fail_create))

    uploader = VectorStoreUploader(client, None, chunk_size_tokens=800, chunk_overlap_tokens=400)

    assert uploader.vector_store_id == "vs_old"


# a deleted store should produce a message that says how to fix it, not only a 404 stack trace.
def test_missing_store_raises_clear_error():
    request = httpx2.Request("GET", "https://api.openai.com/v1/vector_stores/vs_gone/files")
    not_found = NotFoundError("not found", response=httpx2.Response(404, request=request), body=None)

    def list_files(vector_store_id, limit):
        raise not_found

    client = SimpleNamespace(vector_stores=SimpleNamespace(files=SimpleNamespace(list=list_files)))
    uploader = VectorStoreUploader(client, "vs_gone", chunk_size_tokens=800, chunk_overlap_tokens=400)

    with pytest.raises(RuntimeError, match="clear VECTOR_STORE_ID"):
        uploader.list_files()
