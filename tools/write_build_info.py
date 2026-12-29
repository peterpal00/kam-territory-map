"""Write src/kam_map/_build.py so the packaged program knows exactly what it is.

Usage (GitHub Actions):  python tools/write_build_info.py --build 57 --commit <sha>
The version is read from pyproject.toml, the single place where it is set.
"""

from __future__ import annotations

import argparse
import datetime as dt
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "kam_map" / "_build.py"


def main(argv: list[str] | None = None, out: Path = OUT) -> Path:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--commit", default="")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    args = ap.parse_args(argv)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    out.write_text(
        '"""Written by tools/write_build_info.py for a release build. Do not edit or commit."""\n\n'
        f"VERSION = {version!r}\nBUILD = {str(args.build)!r}\nCOMMIT = {args.commit[:12]!r}\nDATE = {args.date!r}\n",
        encoding="utf-8",
    )
    print(f"{out}: {version} build {args.build}")
    return out


if __name__ == "__main__":
    main()
