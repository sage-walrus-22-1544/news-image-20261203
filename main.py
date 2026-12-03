#!/usr/bin/env python3
"""Entry point for the make.fun news-image-20261203 bounty.

`generate.py` renders the front page ahead of time and this repository
ships it as entry.png, so this program's whole job is to place those
bytes where the grader reads them. Standard library only, no network,
and the same bytes out on every run -- the pattern the bounty brief
explicitly allows ("the simplest program copies an image the
repository holds").
"""

import os
import shutil
import sys
from pathlib import Path

IMAGE = "entry.png"


def destination():
    """Grader output dir: env override, /output, else ./output."""
    if override := os.environ.get("MAKEFUN_OUTPUT_DIR"):
        return Path(override)
    return Path("/output") if Path("/output").is_dir() else Path("output")


def main() -> int:
    source = Path(__file__).resolve().parent / IMAGE
    out_dir = destination()
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / IMAGE
    shutil.copyfile(source, target)
    print(f"copied {source.name} -> {target} "
          f"({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
