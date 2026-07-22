# Server development

Copy `.env.example` to your preferred local environment file and provide the
required values. Never commit the populated file.

## Database setup

Create the development database if it does not already exist:

```bash
sudo -u postgres createdb mtg_scanner
```

Install dependencies and apply the database migration from `server/`:

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/alembic upgrade head
```

Download and transactionally import Scryfall's `default_cards` bulk data:

```bash
PYTHONPATH=src .venv/bin/python -m scripts.import_scryfall
```

The command displays separate progress indicators for the download and database
import.

Re-running the importer upserts current printings, replaces searchable card
faces, and removes cards no longer present in the latest bulk file. If an import
fails, the database transaction is rolled back.

## API

Search imported cards directly:

```text
GET /cards/search?q=lightning+bolt&limit=10
```

`POST /image-upload` runs segmentation and OCR, then adds a `matches` array of
ranked Scryfall printings to each detected card result.
