# MTG Scanner

MTG Scanner identifies Magic: The Gathering cards in photographs and helps users
choose their printings. It combines SAM3 segmentation, PaddleOCR title recognition,
a local Scryfall database, and DINOv2 image similarity. Its React interface displays
segmented cards, alternative printings, finish-specific prices, and selection totals.

## Documentation

| Guide | Contents |
| --- | --- |
| [Server](server/README.md) | Backend setup, configuration, model access, migrations, import and indexing |
| [Client](client/README.md) | Frontend setup, API routing, components, selection state and builds |
| [Architecture](docs/architecture.md) | Recognition pipeline, data model, search and ranking behavior |
| [API](docs/api.md) | Endpoints, request validation, response contracts and errors |
| [Development and operations](docs/development.md) | Checks, maintenance, troubleshooting and deployment considerations |
| [Future improvements](POSSIBLE_FUTURE_IMPROVEMENTS.md) | Proposed search optimization, distinct from implemented features |
| [Agent instructions](AGENTS.md) | Documentation workflow, secret handling and required checks |

## Requirements

- Python 3.12 and uv. The backend requires Python `>=3.12,<3.13`.
- Node.js and npm compatible with the locked client dependencies. The repository
  does not pin Node; use a maintained compatible LTS version and verify the build.
- PostgreSQL with `pg_trgm` available and a role permitted to apply migrations.
- Authorized access to the Hugging Face `facebook/sam3` model and network access
  for initial model downloads, Scryfall data, and reference images.
- Memory and disk space for models, bulk data, cached images and embeddings.
  PyTorch selects CUDA when available and otherwise CPU; PaddleOCR runs on CPU.

## Local setup

First complete the database configuration and model authorization described in the
[server guide](server/README.md). From the repository root:

```bash
cd server
uv sync --locked
uv run --locked alembic upgrade head
PYTHONPATH=src uv run --locked python -m scripts.import_scryfall
PYTHONPATH=src uv run --locked python -m scripts.build_visual_index
```

The index build may take substantial time. OCR candidates remain usable for manual
review without available visual matches, but SAM3 and OCR initialization are still
required.

Install frontend dependencies from the repository root:

```bash
npm --prefix client ci
```

## Start the app

From the repository root on Linux or macOS, run `python3 dev.py`. The launcher
starts the backend and frontend in the same terminal. Wait for the backend's
`Server ready` log and open `http://localhost:5173`. Press Ctrl+C to stop both.
If either service exits, the launcher stops the other.

Vite proxies `/api` to the backend on port 8000.
Interactive API documentation is at `http://localhost:8000/docs`; the machine-readable
schema is at `/openapi.json`. To run the services separately, follow the
[server](server/README.md#api) and [client](client/README.md#installation-and-commands)
commands.

## User workflow

1. Choose or paste a JPEG, PNG or WebP photo up to 10 MiB, then upload and scan.
2. Compare each crop with the suggested printing. Suggestions are initially selected
   even when recognition is uncertain.
3. Choose another printing, filtering alternatives by set name or code. Correct an
   OCR title through manual search to retrieve that card's English paper printings.
4. Choose nonfoil or foil pricing. Disregard false detections to exclude them from
   totals, or include them again.
5. Review independent USD/EUR totals and copy the selected-card list to the clipboard.

Prices reflect the last Scryfall import, not live quotes. Missing prices contribute
no amount to that currency's total; the UI reports the number of priced selections.
Each detected copy counts separately. Selections are local browser component state
and disappear on reset or reload. Finish is chosen manually, not inferred.

## Repository layout

```text
dev.py                     Starts both development servers
client/                    React, TypeScript, Material UI, Vite
server/src/api/            FastAPI endpoints
server/src/scanner/        Segmentation, OCR and crop preparation
server/src/services/       Models, imports, indexing and visual matching
server/src/repositories/   SQL retrieval and fuzzy search
server/src/database/       SQLAlchemy models and async sessions
server/src/schemas/        Response contracts
server/src/scripts/        Import and index CLI entry points
server/migrations/         Alembic schema history
server/tests/              unittest-based backend tests
docs/                      Architecture, API and maintenance guides
image_processing.ipynb     OpenCV detection experiment
sam3.ipynb                 SAM behavior and OCR experiment
```

Notebooks are exploratory and are not used by the application. Their image paths
and dependencies may need local adjustment. Ignored `test_images/` assets and a
local `sam3/` checkout are not required tracked application source: the server loads
SAM3 through Transformers. PUBG building experiments were separated from this
project; the remaining SAM notebook can still contain an experimental map path.

## Contributing

Read relevant documentation before implementing changes and update it with the
implementation. See [development](docs/development.md) for checks. Preserve existing
user edits and never commit credentials or populated environment files.
