# kb-vector-sync

A daily job that pulls articles from a Zendesk Help Center, converts them to clean Markdown and keeps an OpenAI vector store in sync by uploading only what changed. An assistant in the OpenAI Playground answers from that store and cites the source article. Design details: [`docs/DESIGN.md`](docs/DESIGN.md).

## Setup and run locally

Requires Python 3.12+ (or Docker) and an OpenAI API key with billing enabled.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.sample .env        # set OPENAI_API_KEY
python main.py             # scrape, convert, sync once, exit
pytest                     # 21 tests, no API keys or network calls to Zendesk/OpenAI
docker build -t kb-vector-sync . && docker run --rm -e API_KEY=sk-... kb-vector-sync main.py
```

The first run finds or creates a vector store named `kb-vector-sync` and logs its id; set it as `VECTOR_STORE_ID`. That run embeds all ~400 files and takes 8–10 minutes; later runs upload only changes and take about 40 seconds. Each run ends with:

```
Summary: added=0 updated=0 skipped=399 removed=0 failed=0 files_embedded=0 chunks_embedded=0 store_files=399 store_chunks=1436
```

## How it works

- **Scrape** with the Help Center API, so pages arrive without navigation or ads. **Convert** with BeautifulSoup + markdownify, keeping headings, links and code blocks; every file starts with an `Article URL:` line.
- **Delta**: each file in the store carries `article_id` and `content_hash` attributes, so the store holds the sync state. New → added, changed hash → updated, same → skipped, unpublished → removed.
- **Chunking**: static, 800 tokens with 400 overlap; a typical article (~1,260 tokens) becomes 2–3 chunks of about one section each. The article URL is repeated about every 400 tokens so mid-article chunks can still be cited. Chunk counts are estimated with `tiktoken`.

## Daily job logs

DigitalOcean App Platform scheduled job ([`.do/app.yaml`](.do/app.yaml)), daily at 03:00 Asia/Bangkok. Public logs: **https://gist.github.com/KhanhDo2604/87eda496687e8e1bf6ce35bbf9b724d3** (`last_run.json`, `run.log`; the *Revisions* tab is the run history).

## Assistant

Playground → Chat with File search on the `kb-vector-sync` store, web search off, system prompt verbatim from [`docs/system_prompt.txt`](docs/system_prompt.txt).

![Assistant answering "How do I add a YouTube video?" with an Article URL citation](docs/playground-answer.png)

## Limitations and what I cut

Spent about 8 hours, prioritizing clean Markdown, a reliable delta sync and a working scheduled job.

- Layout-only tables convert awkwardly and images without alt text are dropped ([example](docs/DESIGN.md#limitations-in-detail)); only `en-us` is synced.
- Two runs started at once with an empty `VECTOR_STORE_ID` can create two stores; pin the id.
- Retrieval quality is only spot-checked by hand: the sample question above and one out-of-scope question, which the assistant declined ([screenshot](docs/DESIGN.md#assistant-checks)). There is no automated evaluation set.
- Not built: a chat UI, alerts on failed runs, a separate store for testing.
