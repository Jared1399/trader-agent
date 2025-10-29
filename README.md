# Scrapper

A compact scraping and signal generation project focused on fetching economic calendar events, embedding them with OpenAI embeddings, and using FAISS for semantic lookup to inform a trading agent.

This repository contains scrapers (using Playwright + stealth), embedding and FAISS helper code, a Telegram notifier, and an AI agent that composes prompts for an LLM to produce trading signals.

## Contents

- `main.py` — example agent (`trader_agent`) that fetches short-term market data, scrapes today's economic news, runs a semantic search over historical events, composes a prompt and sends it to the OpenAI API, then forwards results to Telegram.
- `scrapers/` — scraping modules:
  - `get_news_daily.py` — scrapes today's calendar page (uses Playwright + stealth) and extracts events filtered by currency of interest.
  - `historic_news_scrapper.py` — historical scrapes, parses event pages, generates human-readable descriptions, and inserts embeddings into a local SQLite DB.
- `utils/` — helper utilities:
  - `FAISS_search.py` — builds/uses a FAISS index from embeddings stored in SQLite and performs semantic search using OpenAI embeddings.
  - `telegram_bot.py` — formats a trading signal and sends it to a Telegram chat.
- `config/settings.py` — environment and runtime settings loader. Loads `.env` and optional prompt/context files under `agent_prompts/`.
- `agent_prompts/` — prompt templates used by the agent:
  - `analysis_prompt.txt` — structured prompt the agent fills with market data.
  - `model_context.txt` — system-level instructions for the LLM.
- `data/` — local data directory (intended to hold the SQLite DB).
- `requirements.txt` — Python dependency list.
- `test/test.py` — small script used for ad-hoc testing.

## Quick start

1) Create and activate a Python virtual environment (recommended):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2) Install dependencies:

```bash
pip install -r requirements.txt
```

Note: `playwright` requires a post-install step to download browser binaries. Run:

```bash
python -m playwright install
```

3) Create a `.env` file in the project root with all corresponding variables:

This will attempt to fetch historical calendar pages, extract events, create textual descriptions, call OpenAI embeddings, and store them in a SQLite database.

4) Run the agent (example):

```bash
python main.py
```

This runs `trader_agent()` which:
- Fetches recent M1 and M5 bars from a remote API (configured inside `main.py`).
- Scrapes today’s news via `scrapers/get_news_daily.py`.
- Performs a semantic similarity search against stored embeddings via `utils/FAISS_search.py`.
- Builds a prompt and sends it to OpenAI to generate a trading JSON signal.
- Posts the signal to Telegram via `utils/telegram_bot.py`.

## Configuration notes

- FAISS GPU: control via `FAISS_USE_GPU` env (true/false). If you want to use GPU with FAISS, ensure your FAISS build supports GPU and the runtime environment has CUDA available.

- Data storage: embeddings and events are saved to the local database.

## Important security note

There is a hard-coded Telegram token and chat id inside `utils/telegram_bot.py`. That is insecure — move those values into the `.env` file and update `telegram_bot.py` to read `TELEGRAM_BOT_TOKEN` and `TELEGRAM_BOT_CHAT_ID` from `config.settings` (these variables are already loaded there). Do not commit secrets to source control.

## Dependencies

See `requirements.txt`. Key dependencies include:
- openai (OpenAI client)
- requests
- playwright + playwright_stealth (browser automation)
- lxml
- numpy (< 2 in the current requirements file)
- faiss (local installation may vary by platform)
- python-telegram-bot (or `telegram` package listed)
- dotenv

Note: `faiss` install varies by platform. On Linux you can often install `faiss-cpu` via pipwheel or conda: `pip install faiss-cpu` or `conda install -c pytorch faiss-cpu`.

## Tests

There is a simple `test/test.py` used for quick local checks. There are no formal unit tests; consider adding pytest-based tests for scrapers and FAISS search logic.

## Troubleshooting

- Playwright blocked pages: the scrapers use `playwright_stealth`. If you see blocked responses, try running non-headless or increase timeouts and add delays between requests.
- OpenAI errors: ensure `OPENAI_API_KEY` is set and has sufficient quota.
- FAISS errors: if index building fails due to incompatible vector sizes or empty DB
- Telegram sending fails: check bot token and chat id, and confirm the bot is allowed to post to the target chat.

