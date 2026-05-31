# Contributing

Thanks for helping improve Maintainer Radar.

## Local Setup

```bash
python -m pip install -e .
python -m unittest discover -s tests
```

## Pull Requests

Please keep changes focused, include tests for scanner behavior, and update the README when user-facing commands or report fields change.

## Project Direction

The project is intentionally zero-dependency so maintainers can run it in CI, local checkouts, and constrained automation environments. Features that require network access should remain optional.

