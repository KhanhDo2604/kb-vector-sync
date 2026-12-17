FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TIKTOKEN_CACHE_DIR=/opt/tiktoken

WORKDIR /app

COPY requirements.txt .
# download the tokenizer at build time so each run does not fetch it again.
RUN pip install -r requirements.txt \
    && python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

COPY kb_sync/ kb_sync/
COPY main.py .

RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# "docker run <image>" and "docker run <image> main.py" both run the job once.
ENTRYPOINT ["python"]
CMD ["main.py"]
