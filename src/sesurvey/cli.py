"""Command line: ses simulate | text | weights | report | all."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
TABLES = REPORTS / "tables"


def _simulate(_):
    from .simulate import simulate

    m = simulate(DATA)
    print(
        f"Population {m['population']:,}; invited {m['invited']:,}; "
        f"respondents {m['respondents']:,} ({m['response_rate']:.1%}); comments {m['comments']:,}"
    )


def _text(_):
    from .text import analyse

    m = analyse(DATA, TABLES)
    print(f"Topics: {m['k']} (purity {m['purity']:.2f}); sentiment used: {m['sentiment_used']}")


def _weights(args):
    if shutil.which("Rscript") is None:
        sys.exit("Rscript not found. Install R and the packages listed in R/packages.R.")
    env = {**os.environ, "SES_REPS": str(args.reps)}
    subprocess.run(["Rscript", "R/run_all.R"], cwd=ROOT, env=env, check=True)


def _report(_):
    from .report import write_all

    for p in write_all(ROOT):
        print(f"Wrote {p.relative_to(ROOT)}")


def _all(args):
    _simulate(args)
    _text(args)
    _weights(args)
    _report(args)


def main(argv=None):
    p = argparse.ArgumentParser(prog="ses", description="Student experience survey analysis")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("simulate", help="simulate the population, sample and comments").set_defaults(
        fn=_simulate
    )
    sub.add_parser("text", help="topics and sentiment of the comments").set_defaults(fn=_text)
    w = sub.add_parser("weights", help="weighting, estimates, measurement and Monte Carlo (R)")
    w.add_argument("--reps", type=int, default=300, help="Monte Carlo replicates per scenario")
    w.set_defaults(fn=_weights)
    sub.add_parser("report", help="write the markdown reports and figures").set_defaults(
        fn=_report
    )
    a = sub.add_parser("all", help="run every step in order")
    a.add_argument("--reps", type=int, default=300)
    a.set_defaults(fn=_all)
    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
