"""Command line of the LIFELINE engine.

    python -m src.main verify                  check the master dataset against its checksums
    python -m src.main info 21-40              show a case and validate its module inputs
    python -m src.main samples                 list our group's samples of each tier
"""

import argparse
import sys

from . import loader, validation


def cmd_verify(args):
    problems = loader.verify(args.data)
    for p in problems:
        print("  " + p)
    print(f"{loader.MASTER_VERSION}: " + ("all files match CHECKSUMS.txt" if not problems else "PROBLEMS FOUND"))
    return 0 if not problems else 1


def cmd_info(args):
    case = loader.load_cases([args.case_id], data_dir=args.data)[args.case_id]
    print(case)
    for name in ("crates", "locations", "roads", "waves", "windows", "incidents"):
        print(f"  {name:10} {len(case.table(name)):>7} rows")
    for module, problems in validation.check_case(case).items():
        print(f"  module {module} input: " + ("OK" if not problems else "; ".join(problems)))
    return 0


def cmd_samples(args):
    index = loader.case_index(args.data)
    for tier in "SMLX":
        ids = loader.sample(index, tier)
        print(f"tier {tier}: {len(ids)} cases, first {ids[:6]}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m src.main", description="LIFELINE relief-command engine")
    parser.add_argument("--data", default=loader.DEFAULT_DIR, help="folder with the master dataset CSVs")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify").set_defaults(run=cmd_verify)
    info = sub.add_parser("info")
    info.add_argument("case_id")
    info.set_defaults(run=cmd_info)
    sub.add_parser("samples").set_defaults(run=cmd_samples)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except loader.DataError as exc:
        print(f"data error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
