# Lucy AI

**Snake Nexus Security (Pty) Ltd · Local-first assistant and engineering research**

**Version:** `0.2.0-genesis`
**Status:** private development snapshot — not a production-ready release.

Lucy is a locally hosted assistant prototype for conversation, scheduling, spoken briefings and technical learning workflows. The project uses Python, SQLite-backed local state and a locally running Ollama model. Its educational system distinguishes indexed lessons, recognition results, syntax checks and functionally validated records.

## Architecture

| Component | Responsibility |
| --- | --- |
| `brain.py` | Terminal conversation, local model integration and memory |
| `lucy.py`, `scheduler.py` | Briefings, schedules and reminders |
| `core/` | Routing, identity, response checks, voice and weather integration |
| `learning/` | Educational curriculum, indexing, retrieval, assessment and progress records |
| `intelligence/` | Syntax and SDK-symbol verification utilities |
| `interfaces/` | Experimental graphical interfaces and animations |
| `tools/` | Development diagnostics and maintenance utilities |
| `start-lucy.sh` | Existing Linux startup workflow |
| `VERSION` | Source version identifier |

## Development status

This repository is an initial source-only snapshot of the files exported from the owner's working installation. It does not reproduce the trained/local model, current educational database, personal memory, actual schedule, installed virtual environments or voice assets. Fresh-install and end-to-end functionality have not yet been validated.

- [Setup notes and runtime dependencies](docs/SETUP.md)
- [Static source review and release readiness](docs/SOURCE-REVIEW.md)
- [Example configuration and schedule](examples/)
- [Change history](CHANGELOG.md)

## Check the source

From the repository root, run the static source checker with a locally installed Python 3.12 interpreter:

```bash
python3 scripts/check_source.py
```

This checks syntax and does not start Lucy, load models, run the scheduler, execute generated code or make network requests. It does not establish runtime correctness.

## Data and confidentiality

Keep private memories, knowledge corpora, local schedules, logs, working models, credentials and generated outputs out of Git. The ignore file covers the current runtime directory layout. Review every staged file before committing, since an ignore file alone cannot ensure secrets are absent.

Lucy is a research prototype; it may produce imperfect answers and its background learning tasks may contact external documentation services. Run experimental features only within the operator's authorised environment. Syntax and recognition checks are not proof of correctness or mastery.

## Ownership and contact

Developed by Snake Nexus Security (Pty) Ltd.

- Company: https://github.com/Snake-Nexus-Security
- Website: https://snakenexussecurity.netlify.app/
- Contact: snakenexusdev@gmail.com

Licensing for this initial private source snapshot has not yet been selected. Third-party dependencies and their assets remain subject to their respective licences.
