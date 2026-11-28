import sys

from .cli import main

# Allow running the linter as a module: python3 -m srt_lint file.srt
if __name__ == "__main__":
    sys.exit(main())
