#!/usr/bin/env python3
"""Convenience entry point: `python run.py` runs the full algorithm comparison.

Equivalent to `python -m namematch.report`. Accepts the same flags
(--data, --outdir, --beta).
"""

from __future__ import annotations

from namematch.report import main

if __name__ == "__main__":
    raise SystemExit(main())
