import sys
from .build import build
from .config import DumbJuiceConfigError
import os

def main():
    target_folder = None

    if len(sys.argv) > 1:
        if sys.argv[1] == "build":
            if len(sys.argv) > 2:
                target_folder = sys.argv[2]
        else:
            target_folder = sys.argv[1]

    try:
        build(target_folder)
    except DumbJuiceConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0

if __name__ == "__main__":
    raise SystemExit(main())