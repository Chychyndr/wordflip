# Project instructions

Read .manifest/AGENTS.md once for shared rules and task-specific skill paths. Keep project-specific rules and commands here. Use concise communication and editorial passes; report actual verification and blockers. Avoid rereading unchanged context. This file is project-owned.

Use English for code, comments, documentation, interface text and commits. Russian is the speech language. Use uv and keep the lockfile current. Keep processing local and keep recordings and downloaded models out of Git.

Run `uv run --locked python .manifest/scripts/manifest.py check .` and `uv run --locked python .manifest/scripts/manifest.py run .` before review. Use the wordflip streaming, Windows audio and benchmark skills for changes to the speech pipeline. Verify performance changes on the same input and distinguish estimated playback from measured device latency.

## Skill sources

- [Manifest](https://github.com/Chychyndr/manifest/tree/24c2bb557905563a78ce60db83b08e37efb61dc5) supplies the managed skills and the Python, Desktop and Research profiles.
- [OpenHands uv](https://github.com/OpenHands/extensions/tree/249254e38baf8246f673b7191e6617a3be44ac94/skills/uv) covers dependency management.
- [Python performance optimization](https://github.com/wshobson/agents/tree/6bd882757248cbe78282d8625b61fec169bf3045/plugins/python-development/skills/python-performance-optimization) covers profiling.
