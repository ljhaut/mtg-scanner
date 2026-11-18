# Possible Future Improvements

## Status and scope

This document proposes future work. The search-name table, identity-based response
contract and `GET /cards/{identity_id}/printings` route below are not implemented.
See [architecture](docs/architecture.md) and [API](docs/api.md) for current behavior,
and [development](docs/development.md) for migration and validation practices.

General search currently fuzzy-matches printings and faces. Scan matching and
manual `GET /cards/printings/search` already choose a best title identity before
retrieving English paper printings, but resolve it against printing/face rows
rather than a dedicated unique-name table. The proposed table therefore remains
a query optimization opportunity; identity resolution is not entirely new behavior.

Preserve printing UUIDs for selection and pricing even if retrieval becomes
identity-based. Evaluate compatibility with general search, manual correction,
scan candidate limits and visual ranking. Measure the current queries separately
before replacing them. The sections below describe a proposed target design.

## Search unique card identities instead of every printing

The current fuzzy search runs against every Scryfall printing. Cards with many
printings can therefore produce hundreds of matching rows for a single logical
card name. A future optimization could search a smaller table containing one
logical card identity and its distinct searchable names, then retrieve printing
details only after the identity has been selected.

The intended flow would be:

```text
OCR name
  -> search unique card identities
  -> rank identities
  -> select the best identity
  -> retrieve its available printings
```

### 1. Establish a baseline

Measure the current application query rather than using `SELECT *`:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT
    id,
    oracle_id,
    name,
    set_code,
    collector_number,
    similarity(lower(name), lower('lightning bilt')) AS score
FROM scryfall_cards
WHERE lower(name) % lower('lightning bilt')
ORDER BY score DESC
LIMIT 10;
```

Record the candidate count, rows removed by index recheck, heap blocks,
execution time, total printing count, and distinct `oracle_id` count. Run
`ANALYZE` after bulk imports so query-planner statistics remain current.

### 2. Add a search-name table

Create a purpose-built table containing distinct searchable names for each
logical card identity:

```sql
CREATE TABLE scryfall_card_search_names (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    identity_id UUID NOT NULL,
    representative_card_id UUID NOT NULL
        REFERENCES scryfall_cards(id)
        ON DELETE CASCADE,
    name TEXT NOT NULL,
    lang TEXT NOT NULL,
    source TEXT NOT NULL,
    UNIQUE (identity_id, name, lang)
);
```

`identity_id` would normally contain `oracle_id`. For Scryfall objects without
an `oracle_id`, the printing `id` would be used as a fallback:

```text
identity_id = COALESCE(oracle_id, id)
```

The `source` value would describe where a searchable name came from:

- `card`
- `printed_card`
- `face`
- `printed_face`

This preserves searches across canonical names, localized printed names, and
individual faces of multi-faced cards.

### 3. Add indexes

Add a trigram index for fuzzy matching and a B-tree index for identity lookups:

```sql
CREATE INDEX ix_card_search_names_name_trgm
ON scryfall_card_search_names
USING gin (lower(name) gin_trgm_ops);

CREATE INDEX ix_card_search_names_identity
ON scryfall_card_search_names (identity_id);
```

The existing printing-level trigram indexes should remain until it is confirmed
that no other query requires them.

### 4. Populate search names during import

Extend the Scryfall importer to build distinct search names while processing
cards. For each printing, it should:

1. Determine `identity_id` from `oracle_id`, falling back to `id`.
2. Add the canonical card name.
3. Add `printed_name` when present.
4. Add canonical and printed names for every card face.
5. Deduplicate identical identity, name, and language combinations.
6. Select a representative printing for the identity.

A representative printing could be selected by preferring:

1. An English printing.
2. A printing with a normal image.
3. A non-digital printing.
4. The most recently released printing.

The search-name data should be rebuilt in the same transaction as the card
import so readers never observe mismatched Scryfall versions.

### 5. Replace the fuzzy-search query

Search and rank the smaller identity-name table, keep the strongest matching
name for each identity, and join only the selected representative printing:

```sql
WITH ranked_names AS (
    SELECT
        identity_id,
        representative_card_id,
        name AS matched_name,
        lang,
        source,
        similarity(lower(name), lower(:name)) AS score
    FROM scryfall_card_search_names
    WHERE lower(name) % lower(:name)
),
best_identity_matches AS (
    SELECT DISTINCT ON (identity_id)
        identity_id,
        representative_card_id,
        matched_name,
        lang,
        source,
        score
    FROM ranked_names
    ORDER BY identity_id, score DESC
)
SELECT
    matches.identity_id,
    matches.matched_name,
    matches.lang,
    matches.source,
    matches.score,
    cards.id AS representative_card_id,
    cards.name,
    cards.set_code,
    cards.collector_number,
    cards.image_uris
FROM best_identity_matches AS matches
JOIN scryfall_cards AS cards
    ON cards.id = matches.representative_card_id
ORDER BY matches.score DESC
LIMIT :limit;
```

This would return one result per logical card instead of several printings of
the same card.

### 6. Add printing retrieval

Add an endpoint for fetching all printings after an identity is selected:

```text
GET /cards/{identity_id}/printings
```

Its underlying query could be:

```sql
SELECT *
FROM scryfall_cards
WHERE COALESCE(oracle_id, id) = :identity_id
ORDER BY released_at DESC, set_code, collector_number;
```

The resulting API workflow would be:

- `/cards/search` identifies logical cards.
- `/cards/{identity_id}/printings` lists editions of a selected card.

### 7. Keep scan responses compatible

The scan endpoint could continue returning a `matches` array, but each entry
would represent a logical identity:

```json
{
  "identity_id": "...",
  "name": "Lightning Bolt",
  "matched_name": "Lightning Bolt",
  "score": 0.83,
  "representative_card_id": "...",
  "image_uris": {}
}
```

All printings should be fetched only when the user selects or expands the
candidate.

### 8. Verify correctness

Test at least:

- An exact canonical name.
- An OCR misspelling such as `Lightning Bilt`.
- Front and back names of a double-faced card.
- A localized printed name.
- A card without an `oracle_id`.
- Multiple printings sharing one `oracle_id`.
- A missing `printed_name`.
- Empty and very short OCR input.

Search results should contain one logical identity rather than multiple
printings of that identity.

### 9. Measure the improvement

After populating the new table, run:

```sql
ANALYZE scryfall_card_search_names;
```

Then use `EXPLAIN (ANALYZE, BUFFERS)` to compare candidate rows, index rechecks,
heap blocks, and execution time against the baseline. The expected improvement
comes from fuzzy-matching a smaller purpose-built name set rather than every
physical printing.

### Suggested implementation order

1. Add the search-name model and migration.
2. Backfill it from existing Scryfall rows.
3. Update the importer to maintain it.
4. Add the identity-level repository query.
5. Update `/cards/search` and scan enrichment.
6. Add the printings endpoint.
7. Test correctness and compare execution plans.
8. Remove redundant printing-level trigram indexes only if they are no longer
   used.
