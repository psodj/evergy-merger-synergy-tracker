"""Command line entry point.

  python -m synergy fetch    download PUDL FERC Form 1 tables, extract Evergy utilities
  python -m synergy run      run the analysis, write outputs/
  python -m synergy all      fetch + run
  python -m synergy peers    extract peer utilities from already-downloaded tables
  python -m synergy regassets  pull FERC page 232 (regulatory assets) to check the account 557 exclusion
  python -m synergy demo     build a SYNTHETIC fixture and run on it (code test only)
"""

from __future__ import annotations

import argparse

from . import fetch, pipeline, regassets, synthetic
from .config import real_paths, synthetic_paths


def main(argv=None):
    ap = argparse.ArgumentParser(prog="synergy", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["fetch", "run", "all", "demo", "peers", "regassets"])
    ap.add_argument("--force", action="store_true", help="re-download even if cached")
    args = ap.parse_args(argv)

    if args.command == "demo":
        p = synthetic_paths()
        synthetic.write_fixture(p)
        fetch.extract_evergy(p)
        fetch.extract_peers(p)
        pipeline.run(p, synthetic=True)
        return

    p = real_paths()
    if args.command == "regassets":
        regassets.run(p, force=args.force)
        return
    if args.command in ("fetch", "all"):
        fetch.fetch_all(p, force=args.force)
        print(fetch.extract_evergy(p).to_string(index=False))
    if args.command in ("fetch", "all", "peers"):
        ids = fetch.extract_peers(p)
        if ids is not None:
            print(ids.to_string(index=False))
    if args.command in ("run", "all"):
        pipeline.run(p, synthetic=False)


if __name__ == "__main__":
    main()
