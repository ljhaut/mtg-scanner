# Architecture

This guide describes current source behavior. The
[future-improvements proposal](../POSSIBLE_FUTURE_IMPROVEMENTS.md) describes proposed
work; its schema and routes must not be assumed to exist.

## System boundaries

```mermaid
flowchart TD
    Browser[React client] --> API[FastAPI scan endpoint]
    API --> SAM[SAM3 card masks]
    SAM --> OCR[PaddleOCR titles]
    SAM --> Crop[Rectified card and artwork]
    OCR --> DB[(PostgreSQL Scryfall data)]
    Crop --> DINO[DINOv2 embeddings]
    DINO --> Global[Global artwork shortlist]
    Global --> DB
    DB --> Rank[Visual ranking]
    DINO --> Rank
    Rank --> Browser
    Import[Bulk import CLI] --> DB
    Index[Reference-image indexing CLI] --> DB
```

Inference runs in the backend process. Import and index building are explicit CLI
jobs, not API background tasks. The scan handler does not explicitly save uploads
permanently; no scan-history or user-collection tables exist. The browser displays
reference images and purchase links from stored Scryfall data.

## Recognition pipeline

1. `api/scan.py` validates the declared MIME type and reads at most the size limit
   plus one byte. `scanner/image_processing.py` rewinds and decodes the upload as RGB.
2. SAM3 receives prompt `card`, instance threshold `0.5`, and mask threshold `0.5`.
3. Each mask produces an axis-aligned crop with 12 pixels of padding and a transparent
   WebP data URL for display. The largest mask contour's minimum-area rectangle is
   warped to 630 × 880 pixels for visual embedding. Contours under 100 pixels are
   rejected. The rectified image stays internal and is removed before response
   serialization.
4. OCR uses a heuristic title region: 8–78% of crop width, 4–20% of height. It is
   upscaled, denoised and sharpened. English PaddleOCR fragments are filtered for
   numeric and short digit-leading noise. Retained fragments with confidence at least
   `0.5` are joined into the title; other retained fragments remain visible in `texts`.
5. A nonempty title resolves a best fuzzy card identity and up to 500 English paper
   printings from PostgreSQL. Empty text skips title retrieval.
6. If a rectified image and DINOv2 are available, both the whole card and its artwork
   are embedded. The normalized artwork crop is `(0.07, 0.11, 0.93, 0.58)`.
7. Global artwork search runs alongside title candidates, including when OCR succeeds.
   A lazily loaded in-memory matrix returns up to 30 distinct printing IDs. Candidates
   are merged by printing UUID, then ranked with persistent reference embeddings.
8. The endpoint returns OCR details, crop, ranked candidates, status, source and
   suggested UUID. Suggestions can exist even when confidence is low.

OCR inference or parsing failures are logged and keep the valid detection with empty
`text`/`texts`, allowing artwork or manual fallback. Invalid crops may be skipped,
and mask indexes can have gaps. Visual-stage errors are caught per result and can
leave partial candidates. Failures outside that protected stage can fail the request.

## Search behavior

`repositories/cards.py` uses `pg_trgm` case-insensitive fuzzy matching across canonical,
printed and face names. Eligibility depends on PostgreSQL's `%` trigram operator;
the application does not set a separate similarity-threshold option.

General `/cards/search` deduplicates by printing UUID and orders by strongest name
score and release date. It can return multiple printings of an identity and is not
restricted to English paper cards.

Scan and `/cards/printings/search` first choose the strongest title identity among
English paper cards, using `COALESCE(oracle_id, id)`, then retrieve English paper
printings ordered by release date, set and collector number. Scan retrieval is
capped at 500; manual retrieval has no explicit cap. Identity-resolution ties have
no explicit secondary policy. A retrieved printing's returned name score can differ
from the face score used to resolve its identity.

Global-only candidates fetched by UUID receive name score `0.0`.

## Visual ranking

`services/ai.py` loads `facebook/dinov2-small`. CLS-token embeddings are normalized
and stored as float32 bytes. Similarity is a dot product of normalized vectors.
For multi-face printings, ranking uses the face with the best combined score:

```text
visual_score = 0.8 × artwork_similarity + 0.2 × full_card_similarity
```

Indexed candidates sort ahead of unindexed ones, then by visual score and name
score. When any candidate has a visual score, results are capped at 30; with no
scored candidate, the original list is retained.

| Status | Rule |
| --- | --- |
| `visual_index_unavailable` | No candidate has usable visual scores, or visual processing is unavailable |
| `low_confidence` | Top combined score below `0.72` |
| `ambiguous` | Otherwise, top-two margin below `0.035` or reference-art similarity at least `0.995` |
| `confident` | The preceding checks pass |

These are similarity heuristics, not probabilities. Shared artwork can prevent
confident printing identification. The endpoint falls back to the first match as
suggestion when ranking supplies no suggestion. The browser initially selects it.

Source `title_and_visual` means title candidates existed during the visual path;
`global_visual` means candidates existed there without title candidates; `none`
is the default, including OCR-only retrieval. Source describes the retrieval path,
not proof that OCR and visual evidence independently agree.

## Index lifecycle and compatibility

The global search index is a dense NumPy matrix owned by each API process. A lock
protects lazy loading. Search scores loaded artwork rows, shortlists and deduplicates
printing IDs. Empty embeddings are skipped and inconsistent dimensions are filtered.
An empty index is considered unloaded and can be queried from the database again;
a populated matrix is not automatically refreshed. Restart after index updates.

The builder checks model name, preprocessing version `dinov2-art-full-v1`, and
source-URL fingerprint when skipping existing ready entries. Runtime reads currently
do not enforce model/preprocessing compatibility. Avoid mixed embedding versions:
rebuild consistently and restart all API processes after changing the model, crop
or embedding pipeline. Equal dimensions do not establish semantic compatibility.

## Data model and transactions

| Table | Purpose |
| --- | --- |
| `scryfall_cards` | Printing UUID, shared identity UUID, names, edition metadata, images, prices, links, raw data and import timestamp |
| `scryfall_card_faces` | Unique printing/face pair, searchable names and face metadata |
| `scryfall_bulk_imports` | Successful snapshot metadata and card counts |
| `scryfall_card_visual_index` | Unique printing/face pair, model/version, URLs, fingerprint, embeddings, ready/failed state and error |

Visual face index `-1` denotes a top-level card image; nonnegative indexes refer to
faces. Deleting a printing cascades to its face and visual rows. SQLAlchemy uses
request-scoped async sessions and connection pre-ping. Alembic owns schema changes;
startup does not create tables or run import jobs.

Bulk import is one transaction: faces are replaced, printings upserted, absent cards
deleted and successful import metadata recorded. Failures roll back. Index building
commits completed batches independently, supporting resumption after interruption.

## Frontend and current limits

`ImageUpload` owns file/request state; `ScanResults` owns per-mask selections,
finishes, disregarded rows and manual candidate overrides. Child components render
comparisons, fetch manual printings and total selected prices. See the
[client guide](../client/README.md) for detailed state behavior.

Title/artwork heuristics assume conventional portrait layouts. Glare, sleeves,
overlap, rotation and alternate frames can reduce accuracy. The rectangle warp is
not a general corner or orientation solver. Foil is selected manually.

One scan runs at a time per API process; concurrent scans wait for the gate. Model
inference and index/ranking work are offloaded to worker threads, while database
awaits occur on the event loop. An in-flight worker finishes before cancellation
releases the gate. There is no distributed queue, scan cache, authentication, rate
limiter or dedicated readiness endpoint. Multiple workers each load their own models
and artwork matrix, increasing memory use.
