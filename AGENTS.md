# Repository instructions

## Project skills

- Project-local skills live in `.agents/skills/`. See
  [the skills directory guide](.agents/skills/README.md) for its structure.
- Before starting a task, check this folder for relevant skills. Each skill lives
  in `.agents/skills/<skill-name>/SKILL.md`; read and follow applicable skills
  before implementing changes.
- Add new project-specific skills to this folder, with one directory per skill.
  Keep their instructions and supporting resources up to date with the project.
- Respect each skill's invocation policy. `grill-me` is explicit-only: activate
  it only when the user invokes `$grill-me` or asks to use the `grill-me` skill.
  Do not activate it for ordinary planning, review, or implementation requests,
  or merely because it is mentioned. Checking the skills folder does not invoke it.
- `reviewer-coder` is also explicit-only. When invoked for implementation, follow
  its installed `SKILL.md` to delegate coding to the selected coder
  model and require acceptance from the stronger reviewer. Its invocation authorizes
  that scoped delegation; it does not enable delegation for unrelated tasks.
- These two reusable skills are personal installations under `~/.agents/skills/`,
  available across projects rather than bundled in this repository. Use their
  discovered skill locations; reserve `.agents/skills/` for project-specific skills.

## Use and maintain documentation

- Before implementing any change, read `README.md` and the documentation relevant
  to the affected subsystem. Use it to understand current behavior, setup,
  contracts and known limitations before editing code.
- Documentation map:
  - `server/README.md`: backend setup, configuration, models, migrations, imports,
    indexing and validation.
  - `client/README.md`: frontend setup, routing, components, state and pricing.
  - `docs/architecture.md`: recognition flow, data model, search, ranking and
    embedding compatibility.
  - `docs/api.md`: endpoints, request validation, response fields and errors.
  - `docs/development.md`: workflow, checks, maintenance and troubleshooting.
  - `POSSIBLE_FUTURE_IMPROVEMENTS.md`: proposals, not implemented functionality.
- Verify the source when documentation is incomplete or conflicts with behavior.
  Correct discrepancies as part of the change rather than relying on stale docs.
- Update affected documentation in the same change whenever behavior, endpoints,
  schemas, configuration, commands, dependencies, model preprocessing or workflows
  change. Keep server schemas, client types and API examples consistent.
- For every new feature, enhancement, bug fix, or other behavior change, explicitly
  check that the documentation matches the resulting implementation before marking
  the task complete. This check is required even when documentation changes were
  not requested.
- Review the relevant guides, API examples, setup instructions, and known
  limitations for each affected subsystem. Update missing, outdated, or misleading
  content in the same change. If no documentation update is needed, state that the
  documentation was checked and explain briefly why it remains accurate in the
  completion report or pull request description.
- Preserve unrelated user edits and experimental notebooks. A notebook's local
  image path does not make the entire notebook specific to that image's subject.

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
