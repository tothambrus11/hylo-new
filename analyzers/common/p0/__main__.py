"""python3 -m p0 --language LANG --repo DIR --out facts.jsonl   (run from analyzers/common)"""
import argparse
import sys

from .frontend import FrontEnd


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m p0", description="Reference P0 (token-level) front end; writes site facts")
    ap.add_argument("--language", required=True, choices=["cpp", "rust", "swift", "julia"])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    nf, ns = FrontEnd(a.language).run(a.repo, a.out)
    print(f"p0: {nf} files, {ns} candidate facts -> {a.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
