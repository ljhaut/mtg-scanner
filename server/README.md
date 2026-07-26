# Server development

Copy `.env.example` to your preferred local environment file and provide the
required values. Never commit the populated file.

The API bind address defaults to `0.0.0.0:8000`. Override it with
`SERVER_HOST` and `SERVER_PORT`. Logging defaults to `INFO`; set `LOG_LEVEL` to
`DEBUG`, `WARNING`, `ERROR`, or `CRITICAL` to change application log verbosity.

## Python setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then
create or update the locked development environment from `server/`:

```bash
uv sync --locked
```

Run server-side commands with `uv run`. To add or remove a dependency, use
`uv add <package>` or `uv remove <package>` and commit both `pyproject.toml`
and `uv.lock`.

Format and lint the server:

```bash
uv run ruff format .
uv run ruff check .
```

## Database setup

Create the development database if it does not already exist:

```bash
sudo -u postgres createdb mtg_scanner
```

Apply the database migration from `server/`:

```bash
uv run --locked alembic upgrade head
```

Download and transactionally import Scryfall's `default_cards` bulk data:

```bash
PYTHONPATH=src uv run --locked python -m scripts.import_scryfall
```

The command displays separate progress indicators for the download and database
import.

Re-running the importer upserts current printings, replaces searchable card
faces, and removes cards no longer present in the latest bulk file. If an import
fails, the database transaction is rolled back.

## Visual printing index

After applying migrations and importing Scryfall cards, build the persistent
DINOv2 visual index:

```bash
PYTHONPATH=src uv run --locked python -m scripts.build_visual_index
```

By default, reference images are cached under `.cache/visual-index`. The command
indexes physical English printings, commits completed batches, skips unchanged
successful rows, and retries failed rows when run again. Use `--batch-size`,
`--concurrency`, or `--cache-dir` to tune resource usage.

The API loads the same embedding model at startup. When an indexed visual match
is unavailable or uncertain, scans remain usable and require manual printing
confirmation.

When title OCR finds no database identity, the first such scan lazily loads the
artwork embeddings into an in-memory search matrix. Subsequent OCR failures use
that matrix to retrieve a small global artwork shortlist before applying the
normal art and full-card ranking. Restart the API after rebuilding the visual
index so the in-memory matrix sees newly indexed images.

## API

Start the development API from `server/`:

```bash
uv run --locked python src/main.py
```

Search imported cards directly:

```text
GET /cards/search?q=lightning+bolt&limit=10
```

`POST /image-upload` runs segmentation and OCR, then adds a `matches` array of
ranked Scryfall printings to each detected card result.
