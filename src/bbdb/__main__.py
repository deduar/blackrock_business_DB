"""Allow `python -m bbdb`."""

from bbdb.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
