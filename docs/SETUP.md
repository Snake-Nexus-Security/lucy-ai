# Setup and dependency notes

## Scope

This document describes the extracted source, not a verified fresh-install procedure. Use the original working installation for runtime validation; do not overwrite it with this source-only snapshot.

## Observed dependencies

- Linux (source references POSIX file locking, resource limits, systemd and local processes).
- Python: the reviewed Python files use only standard-library imports and imports from the supplied local modules. Syntax was checked using Python 3.12.
- Ollama: the existing conversation code expects the local endpoint at port 11434 and a model named `lucy:latest`. Its model definition and model weights are absent from this export.
- Voice: the code references a separate Kokoro virtual environment and a synthesis script under `voice/kokoro/`. The fallback references Piper and the Jenny voice model. These runtime files and their exact package manifests were not supplied. Linux audio playback uses `aplay`.
- Optional GUI: Tkinter and working graphical/display/audio support.
- Local validation utilities: the existing code references a C++ compiler, Python syntax tooling and Bubblewrap. Compatibility and sandbox effectiveness were not tested.
- Network access: selected learning and weather modules contact external services. Review and restrict allowed sources before enabling unattended activity.

The core `requirements.txt` intentionally contains no invented package pins. Voice environment requirements must be exported from the original working installation and separately reviewed before a reproducible installer can be prepared.

## Runtime files not included

| Path | Purpose |
| --- | --- |
| `config/identity.txt` | Operator-specific assistant configuration |
| `data/schedule.json` | Local schedule |
| `memory/` | SQLite educational, conversation and correction databases |
| `knowledge/` | Local learning material |
| `voice/`, `models/`, `.venv/` | Runtime models, assets and environments |
| `logs/`, `reports/`, `cache/`, `backups/` | Generated output and private state |

Generic starter examples are provided in `examples/`. They are not copied automatically into an existing installation.

## Before a first runtime test

1. Confirm all local configurations and model resources exist separately.
2. Verify the actual Python and optional voice environment package versions.
3. Confirm runtime directories are writable by the intended account, without elevating permissions unnecessarily.
4. Test the terminal assistant, model access, scheduler and voice independently before starting background activity.
5. Validate database initialization and empty-state behavior on an isolated test copy.
6. Record test outcomes and known limitations.

The existing startup script starts a background scheduler and synchronises educational state before launching the terminal interface. Review that behavior and use a separate test installation first. This export does not include a one-command installer and has not been started.
