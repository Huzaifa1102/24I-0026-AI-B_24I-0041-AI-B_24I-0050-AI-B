"""Command line of the LIFELINE engine.

    python -m src.main verify                  check the master dataset against its checksums
    python -m src.main info 21-40              show a case and validate its module inputs
    python -m src.main samples                 list our group's samples of each tier
    python -m src.main campaign [case_id ...] [--out results/campaign]
                                               run the seven-day campaign (default: our five cases)
"""

import argparse
import csv
import os
import sys

from . import campaign, loader, validation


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


CAMPAIGN_TABLES = ["crates", "locations", "roads", "waves", "windows", "incidents"]
# The deliberately difficult scenario: our trap 48, where fewest roads costs far more than cheapest.
DIFFICULT_CASE = "21-48"


def default_campaign_cases(index):
    """The first case of our sample of each tier, plus the difficult scenario."""
    return [loader.sample(index, tier, 1)[0] for tier in "SMLX"] + [DIFFICULT_CASE]


def cmd_campaign(args):
    index = loader.case_index(args.data)
    ids = args.case_ids or default_campaign_cases(index)
    cases = loader.load_cases(ids, CAMPAIGN_TABLES, args.data, index)
    rows = []
    for case_id in ids:
        days = campaign.run_campaign(cases[case_id])
        text = campaign.format_report(cases[case_id], days)
        print(text + "\n")
        if args.out:
            os.makedirs(args.out, exist_ok=True)
            with open(os.path.join(args.out, f"campaign_{case_id}.txt"), "w", encoding="utf-8") as f:
                f.write(text + "\n")
            t = campaign.totals(days)
            rows.append({"case_id": case_id, "tier": cases[case_id].tier, **t})
    if args.out and rows:
        with open(os.path.join(args.out, "campaign_summary.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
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
    camp = sub.add_parser("campaign")
    camp.add_argument("case_ids", nargs="*")
    camp.add_argument("--out", help="folder for the day-by-day reports and campaign_summary.csv")
    camp.set_defaults(run=cmd_campaign)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except loader.DataError as exc:
        print(f"data error: {exc}", file=sys.stderr)
        return 2
    except validation.InvalidInput as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
