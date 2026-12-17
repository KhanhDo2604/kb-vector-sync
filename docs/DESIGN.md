# Design notes

Details behind the [README](../README.md).

## Pipeline

```
Zendesk API ─▶ scraper ─▶ converter ─▶ articles/*.md ─▶ delta (sha256) ─▶ OpenAI vector store ◀─ Playground assistant
```

- **Scrape** (`kb_sync/scraper.py`): the Help Center API (`/api/v2/help_center/en-us/articles.json`) returns only the article body, so navigation and ads never enter the data. Pagination follows `next_page`; drafts and empty bodies are skipped; 429/5xx responses are retried with backoff. 399 public articles at the time of writing (the sitemap lists 400; the extra one needs a login).
- **Convert** (`kb_sync/converter.py`): BeautifulSoup cleans the HTML, then markdownify keeps headings, links (relative links unchanged), code blocks and tables. Images become `(Image: alt text)`, embedded videos become links, short merged table cells are repeated across their columns. Each file is `<article id>-<slug>.md` and starts with the title and an `Article URL:` line.
- **Delta** (`kb_sync/delta.py`, `main.py`): each uploaded file carries `article_id` and `content_hash` as vector store file attributes, so the store itself holds the sync state and the container needs no disk. New id → added, different hash → updated (the new version is uploaded before the old one is deleted), same hash → skipped, gone from the help center → removed. Runs capped with `MAX_ARTICLES` never delete. Uploads run in a thread pool; a failed file is logged and retried by the next run because its hash still differs.
- **Upload** (`kb_sync/uploader.py`): OpenAI chunks and embeds each file when it is attached to the vector store. With an empty `VECTOR_STORE_ID` the job reuses a store named `kb-vector-sync` before creating one.
- **Report** (`kb_sync/report.py`): after every run, `last_run.json` and `run.log` are written to a GitHub Gist, because platform logs need a login.

## Chunking strategy

Static chunking, 800 tokens with 400 overlap. A typical article is ~1,260 tokens (p90 ~3,300), so it splits into 2–3 chunks that each cover about one section. Smaller chunks cut steps apart; larger ones dilute the embedding. The overlap keeps a step that crosses a chunk boundary whole in the next chunk.

Chunks from the middle of an article would lose the `Article URL:` header the assistant needs to cite. The converter therefore repeats `> Article: <title> | Article URL: <url>` before a section heading whenever at least ~400 tokens have passed since the last one, so nearly every chunk carries a citation. The API does not report chunk counts; they are estimated with `tiktoken` (`cl100k_base`) using the same sliding window.

## Daily job

DigitalOcean App Platform scheduled job, spec in [`.do/app.yaml`](../.do/app.yaml): runs the Docker image at 03:00 Asia/Bangkok and redeploys on every push to `main`. `OPENAI_API_KEY` and `GITHUB_TOKEN` are encrypted secrets set in the console. Job logs live under Activity → Jobs; the public copy is the gist linked in the README.

![Scheduled run on DigitalOcean App Platform: skipped=399, artifacts published](do-job-run.png)

The screenshot shows a schedule of `0 15 * * *` (15:00 Bangkok): the schedule was moved temporarily to trigger a run during testing instead of waiting for 03:00, then set back to `0 3 * * *`, the value in `.do/app.yaml`. The run itself is a real scheduled invocation ("Executed by App Platform"), and every later run appears as a new revision of the public gist.

## Assistant checks

Two manual checks in the Playground. "How do I add a YouTube video?" is answered from the YouTube article with its `Article URL:` (README screenshot). "What's the weather in Ho Chi Minh city today?" is outside the knowledge base: the assistant says the docs cannot provide a forecast and points to the Weather app article instead of answering from general knowledge.

![Assistant declining an out-of-scope weather question and citing the Weather app article](playground-out-of-scope.png)

These are spot checks, not an evaluation set: no test measures how often the right article is retrieved or how consistently out-of-scope questions are declined.

## Limitations in detail

- Layout-only tables (text and images placed side by side) still convert into awkward tables, for example the "MORE ON RS-232" block in [`48241081473043-operational-schedule-troubleshooting.md`](../articles/48241081473043-operational-schedule-troubleshooting.md), which ends up with empty cells and a repeated heading. Telling layout tables from data tables needs guesswork and affects about 15 of 508 tables.
- Images without alt text are dropped, so content shown only in those images is lost to the assistant.
- In-page anchor links (`#WhatYoullNeed`) are kept as the task asks, but Markdown drops the heading ids they point to.
- Two runs started at the same moment with an empty `VECTOR_STORE_ID` (for example `python main.py` locally while the Docker container is running) can each create their own store, because neither finds the other's store yet. This happened once during development. Pin `VECTOR_STORE_ID` in every environment.
