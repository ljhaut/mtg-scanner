# Development and operations

Start with the [overview](../README.md), then read the relevant
[architecture](architecture.md), [API](api.md), [server](../server/README.md) and
[client](../client/README.md) guides before implementing changes.

## Workflow and validation

### Optional reviewer and coder orchestration

Explicitly invoke `$reviewer-coder` with a task or agreed plan to use the personal
orchestration skill installed at `~/.agents/skills/reviewer-coder/SKILL.md`.
By default, `qwen3.8:27b` implements scoped edits through the DGX Spark's Ollama
tunnel, and `gpt-6.2-sol` with high reasoning reviews the plan and resulting diff.
The coordinator runs the checks below and feeds actionable review findings back to
Qwen. The workflow requires the personal Spark setup and access to the requested
reviewer. The personal `spark-ollama` skill documents the tunnel, Ollama API and
edit runner. See the [skills guide](../.agents/skills/README.md) for skill locations.

### Implementation checks

Preserve existing worktree changes and follow [AGENTS.md](../AGENTS.md). Establish
the behavior being changed and its impact on schemas, client types, migrations and
persisted embeddings. Update affected documentation with the implementation; keep
future proposals distinct from current behavior.

After every code change, from `server/`, run both required checks and fix errors
until both pass:

```bash
uv run ruff format .
uv run ruff check .
```

Run backend regression tests from `server/`:

```bash
PYTHONPATH=src uv run --locked python -m unittest discover -s tests -v
```

The tests use standard-library unittest, not pytest. Image-processing tests cover
rotated-mask geometry and artwork cropping; visual tests cover global retrieval,
ranking, confidence, shared-art ambiguity and result limits; Scryfall tests cover
bulk URI selection, compressed JSON Lines and legacy arrays. They require installed
dependencies for imports but do not run a database, full pretrained inference or
end-to-end browser session.

For frontend changes, from `client/`:

```bash
npm run lint
npm run build
```

A Chromium Playwright browser suite is configured with a mocked API. Run `npm run
test:e2e` from `client/` after `npx playwright install chromium --only-shell`. No
real database or model is needed. Manually exercise affected upload/paste, comparison,
title correction, finish, filtering, disregard/include, clipboard and reset behavior.
Include empty/error/loading states, missing prices and responsive layouts where
relevant. Lint success does not establish recognition accuracy.

## Contract and database changes

Keep `server/src/schemas/`, `client/src/types/scan.ts`, service calls and
[api.md](api.md) consistent. Preserve the distinction between printing and identity
UUIDs. Handle omitted null properties and different scan/search candidate semantics.

SQLAlchemy model changes need reviewed Alembic revisions. From `server/`:

```bash
uv run --locked alembic revision --autogenerate -m "Describe the schema change"
```

Autogeneration needs a configured database. Review SQL, indexes, backfills and
extension permissions, and test against a disposable database. Downgrades can
remove data. The API does not apply migrations automatically.

For model or crop changes, review the preprocessing version, persisted embedding
compatibility and rebuild policy. Current runtime reads do not filter ready rows
by model/version. Rebuild consistently and restart all API processes.

## Maintenance

From `server/`, refresh in this order:

```bash
uv run --locked alembic upgrade head
PYTHONPATH=src uv run --locked python -m scripts.import_scryfall
PYTHONPATH=src uv run --locked python -m scripts.build_visual_index
```

Restart API processes afterward. Bulk import atomically refreshes names, prices
and links; indexing commits per batch and can resume. A populated artwork matrix
stays cached until restart. There is no scheduled refresh or live reload command.

PostgreSQL holds imported metadata and persistent embeddings. Back it up through
your installation's administrative workflow before major changes. The reference
cache is derived data and can be downloaded again as needed by future builds.
Avoid overlapping administrative jobs without evaluating their database effects.

## Troubleshooting

| Symptom | Next checks |
| --- | --- |
| API never reaches ready | SAM3 authorization/download, OCR initialization and memory errors in startup logs; both are required |
| DINOv2 failure but API starts | Intentional OCR fallback; fix model access/memory and restart |
| Database connection failure | PostgreSQL availability and privately configured database/role/host; share sanitized details only |
| `pg_trgm` migration failure | Extension availability and migration-role permission, or administrator provisioning |
| Empty search | Successful import, correct database and a known full title; fuzzy matching has an eligibility threshold |
| Wrong title identity | Correct the title and compare printings; manual search resolves one strongest identity |
| Visual index unavailable | Ready rows, embedding model availability and valid rectified crop; build index and restart |
| Stale visual results | Restart every process; each owns a cached artwork matrix |
| Index memory exhaustion | Reduce positive `--batch-size`; model initialization itself also needs memory |
| Download failures | Network/model-host access and per-row errors; rerun builder to retry failed entries |
| Upload rejected | Declared MIME, valid JPEG/PNG/WebP encoding and actual size up to 10 MiB |
| Browser connection error | Backend readiness, request URL and Vite proxy port; changing server port does not change proxy target |
| CORS failure | Direct browser origin must match configured localhost:5173, or use the development proxy |
| Deployed `/api` 404 | Host must proxy and strip `/api`, or rebuild with an appropriate API URL |
| Clipboard failure | Browser clipboard availability/permissions and displayed copy status |
| Incomplete totals | Selected finish, currency-specific price availability and date of last import |
| Missing notebook image | Experiments use local relative paths; adjust inputs independently of application code |

Correlate requests with `X-Request-ID` and server logs. Debug logs can include OCR
fragments and filenames; sanitize shared excerpts. Never read or print secrets
while troubleshooting.

## Deployment considerations

The repository provides development commands rather than a deployment manifest.
Plan database provisioning, private configuration, model access/caches, migration
execution, index storage and scheduled data refresh explicitly.

Build `client/dist/` with `npm run build`. Static hosting must provide a same-origin
`/api` reverse proxy with prefix stripping, or use a bundle built with an explicit
API base and matching CORS. Preview is for local bundle inspection. Backend CORS
is hard-coded in `main.py`, not exposed as a settings variable.

Account for upload limits, long inference requests and memory. Each API worker
loads its own models and artwork matrix. One scan runs at a time per API process;
concurrent scans wait. Model and index work are offloaded to worker threads. There
is no distributed queue or workload isolation. Measure actual concurrent behavior
before choosing worker counts and timeouts.

Authentication, rate limiting, dedicated readiness probes and persisted collections
are not implemented. Arrange access controls and monitoring appropriate to the
hosting environment before exposing expensive inference publicly.
