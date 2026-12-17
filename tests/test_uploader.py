"""Tests for chunk estimation and reading sync state back from the vector store."""

from types import SimpleNamespace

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
