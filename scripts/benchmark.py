from __future__ import annotations

import sys

from resume_builder.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["benchmark", *sys.argv[1:]]))

