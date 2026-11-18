# Server development

The backend uses FastAPI, SQLAlchemy async sessions, PostgreSQL, SAM3, PaddleOCR,
and DINOv2. Start with the [project overview](../README.md),
[architecture](../docs/architecture.md) and [API reference](../docs/api.md).
All commands here run from `server/` unless stated otherwise.

Provision local configuration privately; never commit populated configuration files.
Coding agents must follow [AGENTS.md](../AGENTS.md) and request sanitized details
rather than inspecting environment or credential files.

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

When a valid rectified crop and visual model are available, scanning lazily loads
artwork embeddings into an in-memory search matrix. Global artwork retrieval runs
alongside OCR candidates, including when OCR succeeds, and merges a shortlist before
art and full-card ranking. Restart every API process after rebuilding the index so
its matrix sees the updated images.

## API

To start the API and frontend together after setup, use the
[root launcher](../README.md#start-the-app).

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


## Configuration details

Python 3.12 is required (`>=3.12,<3.13`). The uv project is not installed as a
package; CLI modules and tests therefore use `PYTHONPATH=src`. Alembic adds `src`
through its own configuration. Run commands from `server/` for stable relative paths.

`src/config.py` defines these settings:

| Setting | Behavior |
| --- | --- |
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection using the `postgresql+asyncpg` driver; configure privately for your local role/database |
| `SERVER_HOST` | Default `0.0.0.0` |
| `SERVER_PORT` | Default `8000`, allowed range 1–65535 |
| `LOG_LEVEL` | Default `INFO`; DEBUG, INFO, WARNING, ERROR or CRITICAL |

Pydantic checks local `.env` and `src/.env` paths, with the latter taking precedence
between those files. Process environment values override file values. The main
entry point additionally calls `load_dotenv()` before importing application settings.
The source contains a development database default; do not assume your installation's
authentication matches it. Database creation does not create matching role credentials.

## Model access and hardware

Authorize access to Hugging Face `facebook/sam3` as required by the model, then use
your normal private local authentication workflow. Never embed tokens in notebooks,
source or documentation. Initial execution may download SAM3, `facebook/dinov2-small`
and OCR assets into their caches.

SAM3 and DINOv2 use CUDA if PyTorch reports it available, otherwise CPU. GPU execution
requires compatible PyTorch/CUDA support on the machine; there is no project-specific
GPU toggle. PaddleOCR is English-only and explicitly uses CPU, with document
orientation, unwarping and text-line orientation disabled.

SAM3 and OCR load during API lifespan startup; failure prevents startup. DINOv2
loading is caught separately and allows OCR-only operation if it fails. The index
CLI requires the visual model and does not use that fallback. Wait for the ready
log before uploading; first initialization may take time and substantial memory.

## Migration history and permissions

The initial migration creates `pg_trgm`. The migration role needs permission to
create it, or an administrator must provision it beforehand.

| Revision | Purpose |
| --- | --- |
| `20260721_01` | Cards, faces, bulk-import metadata and trigram indexes |
| `20260722_02` | Purchase links, backfilled from stored raw payloads |
| `20260726_03` | Persistent per-printing/per-face visual index |

Inspect migration state from `server/`:

```bash
uv run --locked alembic current
uv run --locked alembic history
```

The API neither creates tables nor applies migrations. Model changes need a reviewed
Alembic revision and validation on a disposable database. Downgrades may remove data;
see [development](../docs/development.md) for the change workflow.

## Import format and recovery

The importer selects `default_cards` from Scryfall bulk metadata. It prefers a
gzipped JSON Lines download when available and also supports legacy JSON arrays
with streaming parsing. The download is temporary and removed after processing.

A single transaction replaces face rows, upserts printings in batches of 500,
removes absent cards and records successful import metadata. A failure rolls back
the transaction. Failed attempts are not recorded as successful imports. Obsolete
card deletion cascades to dependent faces and visual entries. Reimporting refreshes
prices and purchase links; there is no automatic scheduled refresh or live-price
lookup. The import CLI currently has no batch-size or alternate-file options.

## Visual index behavior and tuning

| Option | Default | Meaning |
| --- | --- | --- |
| `--cache-dir` | `.cache/visual-index` | Reference download cache relative to working directory |
| `--batch-size` | `32` | Source entries per processing batch |
| `--concurrency` | `8` | Maximum concurrent image downloads |

Use positive integer values. Reduce batch size for lower embedding memory use;
reduce concurrency for lower download pressure. Each source embeds two images:
artwork and full-card reference.

Eligible English paper sources require `art_crop` and a full-card image, preferring
`border_crop`, then `normal`, `large` and `png`. Individual faces may be indexed.
Source URLs determine fingerprints. Ready rows are skipped only when fingerprint,
model name and preprocessing version match. Download failures retry up to three
times with backoff, are recorded per source, and are eligible for a later build.
Downloaded images use hashed cache filenames.

Completed batches commit independently. An interruption preserves earlier batches.
Embedding-stage failures can abort a batch rather than become per-source failed
rows; inspect logs as well as final counts. Restart API processes after rebuilding
because loaded artwork matrices are not automatically invalidated. Runtime reads
currently do not enforce model/version compatibility; see
[architecture](../docs/architecture.md) before changing embeddings or crop rules.

## API startup and endpoints

The supplied startup command does not enable automatic reload. Interactive docs
are at `http://localhost:8000/docs`, ReDoc at `/redoc`, and OpenAPI at
`/openapi.json`. There is no custom health endpoint.

| Route | Purpose |
| --- | --- |
| `POST /image-upload` | Segment and recognize uploaded cards |
| `GET /cards/search` | General printing/face fuzzy search, bounded result count |
| `GET /cards/printings/search` | Resolve a title and retrieve its English paper printings |

Vite adds `/api` only as a development proxy prefix. Direct browser origins are
currently restricted by CORS to `http://localhost:5173`. See the
[API guide](../docs/api.md) for fields, validation and errors.

## Tests and logging

From `server/`:

```bash
uv run ruff format .
uv run ruff check .
PYTHONPATH=src uv run --locked python -m unittest discover -s tests -v
```

Tests use standard unittest and cover image geometry, visual ranking/global
retrieval, and bulk-file parsing. They do not test a live database, full pretrained
inference or browser behavior. Installed ML dependencies are needed for imports.

Console request logs include method, path, status, elapsed time and request ID.
Valid supplied `X-Request-ID` headers are reused; otherwise a UUID is generated.
Normally returned responses include the header. Debug logging can expose upload
filenames and OCR fragments, so share sanitized excerpts only.

See [development and operations](../docs/development.md) for maintenance order,
troubleshooting, schema changes and deployment considerations.
