#!/usr/bin/env python3
"""Compatibility entry point for the original poetry analyzer draft.

Use `poetry-analyze` or `python -m computational_linguistics.cli` for the
maintained interface.
"""

from computational_linguistics.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
