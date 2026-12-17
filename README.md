# kb-vector-sync

A daily job that pulls help center articles from a Zendesk Help Center, converts them to clean Markdown and keeps an OpenAI vector store in sync by uploading only what changed. A support assistant created in the OpenAI Playground answers questions from that vector store (RAG) and cites the source article.

```
Zendesk API ─▶ scraper ─▶ converter ─▶ articles/*.md ─▶ delta (sha256) ─▶ OpenAI vector store ◀─ Playground assistant
```

## Setup

Requires Python 3.12+ (or Docker) and an OpenAI API key with billing enabled.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.sample .env   # set OPENAI_API_KEY; leave VECTOR_STORE_ID empty on the first run
```

## Run locally

```bash
python main.py                                        # scrape, convert, sync once, exit
docker build -t kb-vector-sync .
docker run --rm -e API_KEY=sk-... kb-vector-sync main.py   # or --env-file .env
pytest                                                # 21 offline tests
```

The first run finds or creates a vector store named `kb-vector-sync` and logs its id; put it in `VECTOR_STORE_ID`.

> **First run vs. daily runs:** the first run against an empty store uploads and embeds all ~400 files, which takes 8-10 minutes even with 8 parallel uploads (`UPLOAD_WORKERS`). Later runs only upload what changed; with no changes a run takes about 40 seconds and embeds nothing.

Every run ends with a line like:

```
Summary: added=0 updated=0 skipped=399 removed=0 failed=0 files_embedded=0 chunks_embedded=0 store_files=399 store_chunks=1436
```

## How it works

- **Scrape**: the Help Center API (`/api/v2/help_center/en-us/articles.json`) returns only the article body, so navigation and ads never enter the data. Pagination follows `next_page`; drafts and empty bodies are skipped; 429/5xx responses are retried with backoff. 399 public articles at the time of writing.
- **Convert**: BeautifulSoup cleans the HTML, then markdownify keeps headings, links (relative links unchanged), code blocks and tables. Images become `(Image: alt text)`, embedded videos become links, short merged table cells are repeated across their columns. Each file is `<article id>-<slug>.md` and starts with the title and an `Article URL:` line.
- **Delta**: each uploaded file carries `article_id` and `content_hash` as vector store file attributes, so the store itself holds the sync state and the container needs no disk. New id → added, different hash → updated (new version uploaded before the old one is deleted), same hash → skipped, gone from the help center → removed. Uploads run in a thread pool; a failed file is logged and retried by the next run.

## Chunking strategy

Static chunking, 800 tokens with 400 overlap. A typical article is ~1,260 tokens, so it splits into 2–3 chunks that each cover about one section; overlap keeps a step that crosses a boundary whole in the next chunk. Because chunks from the middle of an article would lose the `Article URL:` header, the converter repeats `> Article: <title> | Article URL: <url>` before a section heading roughly every 400 tokens, so nearly every chunk can be cited. The API does not report chunk counts, so they are estimated with `tiktoken` using the same window.

## Daily job

DigitalOcean App Platform scheduled job (spec in [`.do/app.yaml`](.do/app.yaml)): runs the Docker image at 03:00 Asia/Bangkok, redeploys on every push to `main`. Secrets are set in the DigitalOcean console.

**Job logs (public):** https://gist.github.com/KhanhDo2604/87eda496687e8e1bf6ce35bbf9b724d3 — each run updates `last_run.json` and `run.log`; the gist's _Revisions_ tab is the run history.

![Scheduled run on DigitalOcean App Platform: skipped=399, artifacts published](docs/do-job-run.png)

## Assistant

Playground → Chat, File search on with the `kb-vector-sync` store, web search off, system prompt verbatim from [`docs/system_prompt.txt`](docs/system_prompt.txt). The Assistants API is deprecated, so a saved Responses prompt plays that role.

![Assistant answering "How do I add a YouTube video?" with an Article URL citation](docs/playground-answer.png)

## Known limitations and what I cut

Spent about 8 hours. I prioritized clean Markdown, a reliable delta sync and a working scheduled job over a chat UI and alerting.

- Layout-only tables (text and images placed side by side) still convert into awkward tables, for example the "MORE ON RS-232" block in [`48241081473043-operational-schedule-troubleshooting.md`](articles/48241081473043-operational-schedule-troubleshooting.md), which ends up with empty cells and a repeated heading. Images without alt text are dropped.
- Chunk counts are estimates (the API does not report them); only the `en-us` locale is synced.
- Two runs started at the same moment with an empty `VECTOR_STORE_ID` (for example `python main.py` locally while the Docker container is running) can each create their own store, because neither finds the other's store yet. This happened once during development. Pin `VECTOR_STORE_ID` in every environment.
- Not built: a chat UI, alerting on failed runs, and a vector store per environment for testing.
