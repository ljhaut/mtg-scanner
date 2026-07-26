# Repository instructions

## Secrets and environment files

- Never read, print, search, inspect, or modify `.env` files.
- Never include `.env` files in broad file searches or commands.
- Exclude `.env`, `.env.*`, and credential files from `find`, `rg`, `grep`,
  `git diff`, and similar operations.
- `.env.example` files may be read because they must contain placeholders only.
- Ask the user for sanitized configuration details when they are required.
- Never print environment variables, tokens, passwords, credentials, or secrets.

## Python formatting and linting

- After every code change, run these commands from the `server/` directory:

  ```bash
  uv run ruff format .
  uv run ruff check .
  ```

- Fix every error reported by Ruff, then rerun both commands until they pass.
