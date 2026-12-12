# Blackrock Business Database (BBDB)

A traceable, de-duplicated and searchable database of businesses trading in Blackrock, Co. Dublin - built from multiple cross-checked sources and repeatable for other Irish towns.

**Status:** Phase 1 in progress - boundary, OSM sample and source access done; multi-source sample and review template pending

## Confirmed scope

- Official Blackrock polygon + Eircode/distance flags
- Premises + service trades, flagged by premises type
- Free/open sources first; paid APIs only if they clearly add coverage
- Outputs: Excel + CSV + SQLite
- Built for quarterly refresh; first run is a snapshot

## Documents

- [Discovery & Definition](docs/01-discovery-and-definition.md) - scope, definitions, sources, data model, architecture, delivery plan, confirmed decisions and cycle-1 review.
- [Phase 1 - Source access, boundary and sample](docs/02-phase1-source-access.md) - what was tested, what was blocked, licence decisions and the OSM sample.
- [Phase 1 examples](docs/examples/README.md) - the committed sample files and OSM attribution.

## Next step

Finish Phase 1: build the Excel review template, cross-check a few sample businesses against a second source, count businesses inside the full boundary with a bulk OSM extract, and confirm the A94 Eircode prefix.

## Development

Local development uses a virtual environment (`uv` recommended, plain `venv` also works):

```bash
uv sync --extra dev
uv run ruff check .
uv run ruff format --check .
uv run pytest --cov=bbdb
```

Or with plain Python:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
pytest
```

## Docker

The image contains code only; configuration, data and output are mounted at runtime.

```bash
docker build -t bbdb .
docker run --rm bbdb --help

# Run a pipeline command with host directories mounted
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$PWD/config:/app/config:ro" \
  -v "$PWD/data:/app/data" \
  -v "$PWD/output:/app/output" \
  bbdb qa --town blackrock
```

Security notes:

- The container runs as a non-root user.
- `.env` and data files are excluded from the image by `.dockerignore`; secrets are passed at runtime.
- For a tighter sandbox, add `--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges` and drop network access when not ingesting (`--network none`).
- A container isolates processes and dependencies, but is not a full VM-level security boundary. Use rootless Docker and resource limits if the workload is untrusted.

## CI

`.github/workflows/ci.yml` runs on pushes to `main` and pull requests:

1. **Lint** - Ruff check + format check.
2. **Test** - Pytest with coverage.
3. **Build** - Docker image build and a `--help` smoke test.

