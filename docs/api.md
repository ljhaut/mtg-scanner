# API reference

The default development base is `http://localhost:8000`. `/api` is a Vite proxy
prefix, not a backend route prefix. FastAPI exposes `/docs`, `/redoc` and
`/openapi.json`; update this guide alongside schemas and client types.

## Image scan

`POST /image-upload` accepts multipart field `file`. Declared MIME type must be
`image/jpeg`, `image/png` or `image/webp`. Maximum size is 10 × 1024 × 1024 bytes
(10 MiB). The server also attempts image decoding.

```bash
curl -X POST http://localhost:8000/image-upload \
  -F 'file=@/path/to/cards.jpg;type=image/jpeg'
```

The response envelope is `{"results": [...]}`. No detections returns a successful
empty array. Detection fields:

| Field | Meaning |
| --- | --- |
| `mask_index` | Nonnegative per-scan identifier; gaps are possible |
| `card_image` | Transparent WebP data URL, when available |
| `text` | OCR fragments joined for name matching |
| `texts` | Fragment objects with `text` and `confidence` between 0 and 1 |
| `matches` | Ranked printing candidates |
| `recognition_status` | `confident`, `ambiguous`, `low_confidence`, `visual_index_unavailable` |
| `recognition_source` | `title_and_visual`, `global_visual`, `none` |
| `suggested_printing_id` | Suggested printing UUID, when available |

Routes omit null properties during serialization. Consumers must allow missing
optional properties. An illustrative result without candidates or an available crop:

```json
{
  "results": [{
    "mask_index": 0,
    "text": "",
    "texts": [],
    "matches": [],
    "recognition_status": "visual_index_unavailable",
    "recognition_source": "none"
  }]
}
```

Suggestions may still exist for uncertain or OCR-only matches. See
[architecture](architecture.md) for ranking thresholds and source semantics.

## General card search

`GET /cards/search` accepts required `q` (2–200 characters) and optional `limit`
(integer 1–50, default 10).

```bash
curl --get http://localhost:8000/cards/search \
  --data-urlencode 'q=lightning bolt' --data-urlencode 'limit=10'
```

Returns `{"results": [...]}` with one row per matching printing UUID, sorted by
strongest trigram name similarity and release date. Multiple printings can share
an identity. Canonical, printed and face names are searched. This endpoint does
not restrict results to English paper cards.

## Printing search for a title

`GET /cards/printings/search` accepts required `q` (2–200 characters). There is no
supported limit or pagination parameter.

```bash
curl --get http://localhost:8000/cards/printings/search \
  --data-urlencode 'q=lightning bolt'
```

Resolves the strongest fuzzy title identity among English paper cards, then returns
its English paper printings ordered by descending release date, set and collector
number. No identity match returns an empty results array. Unlike scanning, this
route has no explicit candidate cap and does not visually rerank results. The
browser uses it for manual title correction.

## Printing candidate contract

| Field | Type and meaning |
| --- | --- |
| `id` | Scryfall printing UUID string |
| `oracle_id` | Shared card identity UUID, when present |
| `name` | Canonical name |
| `set_code`, `set_name` | Edition identifiers |
| `collector_number` | String, including possible nonnumeric characters |
| `released_at` | ISO date, when known |
| `rarity` | Scryfall rarity string |
| `image_uris` | Optional format-to-URL map, e.g. `normal`, `art_crop`, `border_crop` |
| `prices` | Currency/finish keys with decimal strings or unavailable values |
| `purchase_uris` | Optional purchase links such as `tcgplayer`, `cardmarket`, `cardhoarder` |
| `score` | Name similarity from 0 to 1; global-only candidates use 0 |
| `name_score` | Explicit name score on enriched scan results |
| `art_score`, `full_card_score` | Optional cosine similarities from −1 to 1 |
| `visual_score` | Optional weighted similarity from −1 to 1 |

Search-only responses may omit visual and explicit name-score fields. Price keys
can include `usd`, `usd_foil`, `usd_etched`, `eur`, `eur_foil` and `tix`. Missing
values mean unavailable, not a market price of zero. Prices and links reflect the
last import, not live quotes. Image, price and purchase objects permit extra keys.

## Errors and tracing

| Status | Typical cause |
| --- | --- |
| `400` | Image cannot be identified by the decoder |
| `413` | File exceeds 10 MiB |
| `415` | Unsupported declared MIME type |
| `422` | Missing upload field or invalid query length/limit |
| `500` | Unhandled inference, database or infrastructure error |

Explicit handler errors use a `detail` string. FastAPI validation errors use a
structured `detail` array. Not every decoding failure is mapped to a custom error.
OCR inference or parsing failures log the error and keep the valid detection with
empty `text`/`texts`; invalid crops may be skipped, and mask indexes can have gaps.
Visual failures can produce partial results.

Middleware logs method, path, status, duration and request ID. Normally returned
responses include `X-Request-ID`. Supplied IDs matching `[A-Za-z0-9._-]{1,128}`
are reused; otherwise a UUID is generated. Unhandled exceptions are logged with
that ID but are not guaranteed to return the header.

One scan runs at a time per API process; concurrent scans wait. Model and index work
are offloaded to worker threads. No authentication, collection persistence, deletion
API or custom health endpoint is currently implemented. See [operations](development.md)
before public hosting.
