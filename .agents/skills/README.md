# Project skills

This folder is reserved for workflows specific to MTG Scanner. There are currently
no project-local skills. Add future skills as `<skill-name>/SKILL.md`, with any
supporting resources in that skill directory.

## Personal skills shared across projects

`grill-me`, `reviewer-coder`, and `spark-ollama` are installed in the user-level `~/.agents/skills/`
folder, outside this repository. Codex discovers user-level skills across projects.
They are personal installations and are not included when someone clones this repo.

- `$grill-me`: challenge an idea through focused questions.
- `$reviewer-coder`: implement with the Spark’s Qwen model and review with GPT-6.2 Sol.
- `$spark-ollama`: use the personal Spark tunnel, Ollama API, and Qwen edit runner.

`grill-me` and `reviewer-coder` are explicit-only. Invoke them by name or ask to use them;
checking a skills folder or mentioning a skill does not activate it. If a newly
installed skill does not appear, restart Codex.

Read applicable skills before using them and follow the active project's agent
instructions and validation requirements. See [AGENTS.md](../../AGENTS.md).

Discovery reference: [official skill documentation](https://learn.chatgpt.com/docs/build-skills).
