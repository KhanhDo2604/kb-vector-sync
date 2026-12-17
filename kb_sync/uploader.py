"""Upload Markdown files to an OpenAI vector store and track them by article id."""

import logging
import math
from dataclasses import dataclass
from pathlib import Path

import tiktoken
from openai import OpenAI

logger = logging.getLogger(__name__)

VECTOR_STORE_NAME = "kb-vector-sync"
# the encoding used by OpenAI's text-embedding-3 models.
_ENCODING = tiktoken.get_encoding("cl100k_base")


@dataclass(frozen=True)
class RemoteFile:
    file_id: str
    content_hash: str


def estimate_chunks(text: str, chunk_size: int, overlap: int) -> int:
    """Estimate how many chunks static chunking produces; the API does not report it."""
    tokens = len(_ENCODING.encode(text))
    if tokens <= chunk_size:
        return 1
    return 1 + math.ceil((tokens - chunk_size) / (chunk_size - overlap))


class VectorStoreUploader:
    def __init__(
        self,
        client: OpenAI,
        vector_store_id: str | None,
        chunk_size_tokens: int,
        chunk_overlap_tokens: int,
    ) -> None:
        self._client = client
        self._chunking_strategy = {
            "type": "static",
            "static": {
                "max_chunk_size_tokens": chunk_size_tokens,
                "chunk_overlap_tokens": chunk_overlap_tokens,
            },
        }
        self.vector_store_id = vector_store_id or self._create_vector_store()

    def _create_vector_store(self) -> str:
        store = self._client.vector_stores.create(name=VECTOR_STORE_NAME)
        logger.info("Created vector store %s; set VECTOR_STORE_ID to reuse it", store.id)
        return store.id

    def list_files(self) -> dict[int, RemoteFile]:
        """Return files already in the store, keyed by article id (read from file attributes)."""
        remote: dict[int, RemoteFile] = {}
        # the SDK page object follows the cursor automatically when iterated.
        for item in self._client.vector_stores.files.list(self.vector_store_id, limit=100):
            attributes = item.attributes or {}
            article_id = attributes.get("article_id")
            if article_id is None:
                continue
            remote[int(article_id)] = RemoteFile(
                file_id=item.id,
                content_hash=str(attributes.get("content_hash", "")),
            )
        return remote

    def upload(self, path: Path, article_id: int, content_hash: str) -> str:
        """Upload a file, attach it to the store and wait until it is embedded."""
        with path.open("rb") as handle:
            uploaded = self._client.files.create(file=handle, purpose="assistants")

        result = self._client.vector_stores.files.create_and_poll(
            uploaded.id,
            vector_store_id=self.vector_store_id,
            # attributes are strings: article ids are too large to trust as floats everywhere.
            attributes={"article_id": str(article_id), "content_hash": content_hash},
            chunking_strategy=self._chunking_strategy,
        )
        if result.status != "completed":
            raise RuntimeError(f"Embedding {path.name} ended with status {result.status}: {result.last_error}")
        return uploaded.id

    def delete(self, file_id: str) -> None:
        """Detach a file from the store and delete the underlying file object."""
        self._client.vector_stores.files.delete(file_id, vector_store_id=self.vector_store_id)
        self._client.files.delete(file_id)
