"""Daily job: scrape help center articles and sync the changes to the vector store."""

import io
import json
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from openai import OpenAI

from kb_sync.config import ConfigError, Settings, load_settings
from kb_sync.converter import write_articles
from kb_sync.delta import content_hash, plan_sync
from kb_sync.report import publish_to_gist
from kb_sync.scraper import fetch_articles
from kb_sync.uploader import VectorStoreUploader, estimate_chunks

logger = logging.getLogger("kb_sync")

LAST_RUN_PATH = Path("last_run.json")


def run(settings: Settings) -> dict:
    started = time.monotonic()

    articles = fetch_articles(settings.zendesk_base_url, settings.locale, settings.max_articles)
    paths = write_articles(articles, settings.output_dir)
    texts = {article_id: path.read_text(encoding="utf-8") for article_id, path in paths.items()}
    local_hashes = {article_id: content_hash(text) for article_id, text in texts.items()}
    logger.info("Wrote %d Markdown files to %s", len(paths), settings.output_dir)

    uploader = VectorStoreUploader(
        # extra retries absorb rate-limit responses when several uploads run at once.
        OpenAI(api_key=settings.openai_api_key, max_retries=5),
        settings.vector_store_id,
        settings.chunk_size_tokens,
        settings.chunk_overlap_tokens,
    )
    remote = uploader.list_files()
    plan = plan_sync(local_hashes, remote)

    def chunks_for(article_id: int) -> int:
        return estimate_chunks(texts[article_id], settings.chunk_size_tokens, settings.chunk_overlap_tokens)

    def add(article_id: int) -> None:
        uploader.upload(paths[article_id], article_id, local_hashes[article_id])

    def update(article_id: int) -> None:
        # upload the new version first so the article is never missing from the store.
        uploader.upload(paths[article_id], article_id, local_hashes[article_id])
        uploader.delete(remote[article_id].file_id)

    def remove(article_id: int) -> None:
        uploader.delete(remote[article_id].file_id)

    tasks = [(add, article_id) for article_id in plan.added]
    tasks += [(update, article_id) for article_id in plan.updated]
    # a capped run only sees part of the help center, so it must not delete anything.
    if settings.max_articles == 0:
        tasks += [(remove, article_id) for article_id in plan.removed]

    counts = {"add": 0, "update": 0, "remove": 0}
    failed: list[int] = []
    chunks_embedded = 0

    # uploads spend most of their time waiting on the network, so threads speed them up well.
    with ThreadPoolExecutor(max_workers=settings.upload_workers) as pool:
        futures = {pool.submit(action, article_id): (action.__name__, article_id) for action, article_id in tasks}
        for future in as_completed(futures):
            action_name, article_id = futures[future]
            try:
                future.result()
            except Exception:
                logger.exception("Failed to %s article %d", action_name, article_id)
                failed.append(article_id)
                continue
            counts[action_name] += 1
            if action_name != "remove":
                chunks_embedded += chunks_for(article_id)
            logger.info("%s article %d", action_name.capitalize(), article_id)

    return {
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duration_seconds": round(time.monotonic() - started, 1),
        "vector_store_id": uploader.vector_store_id,
        "articles_scraped": len(articles),
        "added": counts["add"],
        "updated": counts["update"],
        "skipped": len(plan.skipped),
        "removed": counts["remove"],
        "failed": len(failed),
        "files_embedded": counts["add"] + counts["update"],
        "chunks_embedded": chunks_embedded,
        "store_files": len(plan.skipped) + counts["add"] + counts["update"],
        "store_chunks": sum(chunks_for(article_id) for article_id in texts),
    }


def setup_logging() -> io.StringIO:
    """Log to stdout for the platform and to a buffer that is published as run.log."""
    buffer = io.StringIO()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", datefmt="%Y-%m-%dT%H:%M:%SZ")
    # UTC everywhere, so log lines match finished_at in last_run.json wherever the job runs.
    formatter.converter = time.gmtime
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in (logging.StreamHandler(sys.stdout), logging.StreamHandler(buffer)):
        handler.setFormatter(formatter)
        root.addHandler(handler)
    # one line per HTTP request drowns out the job's own messages.
    for noisy in ("httpx", "httpx2", "openai"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return buffer


def publish_artifacts(settings: Settings | None, summary: dict, log_buffer: io.StringIO) -> None:
    if not settings or not (settings.github_token and settings.gist_id):
        logger.info("GITHUB_TOKEN or GIST_ID not set; skipping artifact upload")
        return
    try:
        url = publish_to_gist(
            settings.github_token,
            settings.gist_id,
            {"last_run.json": json.dumps(summary, indent=2) + "\n", "run.log": log_buffer.getvalue()},
        )
        logger.info("Published run artifacts to %s", url)
    except Exception:
        # the sync itself succeeded or failed already; a reporting problem should not change that.
        logger.exception("Failed to publish run artifacts")


def main() -> int:
    log_buffer = setup_logging()
    settings: Settings | None = None
    try:
        settings = load_settings()
        summary = run(settings)
        summary["status"] = "failed" if summary["failed"] else "success"
    except ConfigError as exc:
        logger.error("Configuration error: %s", exc)
        return 1
    except Exception as exc:
        logger.exception("Sync run failed")
        summary = {
            "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": "error",
            "error": f"{type(exc).__name__}: {exc}",
        }
    else:
        logger.info(
            "Summary: added=%d updated=%d skipped=%d removed=%d failed=%d "
            "files_embedded=%d chunks_embedded=%d store_files=%d store_chunks=%d",
            summary["added"],
            summary["updated"],
            summary["skipped"],
            summary["removed"],
            summary["failed"],
            summary["files_embedded"],
            summary["chunks_embedded"],
            summary["store_files"],
            summary["store_chunks"],
        )

    LAST_RUN_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    publish_artifacts(settings, summary, log_buffer)
    return 0 if summary["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
