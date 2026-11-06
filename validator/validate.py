"""Checks cases.xlsx against the Iteration 1 rules (Section 4, V1 to V8).

    python validator/validate.py cases.xlsx
    python validator/validate.py cases.xlsx --tests validator/tests --out validation_report.txt

Prints PASS or the broken rules for every case. Everything is recomputed from
the rows; no stored field (tier, counts, claims, lengths) is trusted. With
--tests, every workbook in that folder is checked too: files named valid_*
must be accepted and all others (the broken copies) rejected. A test copy
holds a single case, so the whole-workbook rules (50 cases, variety rules)
are skipped for it.
"""

import argparse
import os
import re
import sys

from openpyxl import load_workbook

import check_crates
import check_events
import check_network
import check_pipeline
import check_planning
import check_radio
import check_variety
import spec

CASE_CHECKS = [check_network, check_crates, check_events, check_pipeline, check_radio, check_planning]
WORKBOOK_CHECKS = [check_network, check_crates, check_planning, check_variety]
CASE_ID = re.compile(r"^(\d+)-(\d\d)$")
SHOWN_PER_RULE = 3


class CaseData:
    """The rows of one case on every sheet (case_id removed) and its errors.
    Tier and scenario come from the case number, never from the cases sheet."""

    def __init__(self, case_id, seed, case_no):
        self.id = case_id
        self.seed = seed
        self.no = case_no
        self.tier = spec.tier_of(case_no)
        self.scenario = spec.scenario_of(case_no)
        self.signature = self.tier != "X"
        self.sheets = {name: [] for name in spec.SHEETS}
        self.row = {}
        self.case_rows = 0
        self.errors = []
        self.hidden = {}

    def fail(self, code, message):
        record_error(self.errors, self.hidden, code, message)

    def claim(self, name):
        rows = self.sheets["claims"]
        return rows[0][spec.SHEETS["claims"].index(name) - 1] if len(rows) == 1 else None


def record_error(errors, hidden, code, message):
    """Keep the first few messages of each rule so one bad sheet does not
    flood the report; count the rest."""
    key = (code, message.split(":")[0])
    shown = sum(1 for c, m in errors if (c, m.split(":")[0]) == key)
    if shown < SHOWN_PER_RULE:
        errors.append((code, message))
    else:
        hidden[key] = hidden.get(key, 0) + 1


def cell_ok(column, value):
    if column in spec.TEXT_COLUMNS:
        return isinstance(value, str) and value != "" and value.isascii() and not value.startswith("=")
    return type(value) is int  # bool and float are rejected


def load(path, fail_workbook):
    """Reads every sheet and groups the rows by case_id (V1 format checks)."""
    wb = load_workbook(path, read_only=True)
    if wb.sheetnames != list(spec.SHEETS):
        fail_workbook("V1", f"sheets: found {wb.sheetnames}, expected the 20 sheets of Section 3 in order")
    cases = {}
    for name, header in spec.SHEETS.items():
        if name not in wb.sheetnames:
            continue
        rows = wb[name].iter_rows(values_only=True)
        first = next(rows, None)
        if first is None or list(first) != header:
            fail_workbook("V1", f"{name}: header is {list(first or [])}, expected {header}")
            if first is None or len(first) != len(header):
                continue
        previous = None
        for line, row in enumerate(rows, start=2):
            where = f"{name} row {line}"
            if all(v is None for v in row):
                fail_workbook("V1", f"{where}: empty row")
                continue
            match = CASE_ID.match(row[0]) if isinstance(row[0], str) else None
            if not match:
                fail_workbook("V1", f"{where}: case_id {row[0]!r} is not <seed>-<two digits>")
                continue
            case = cases.get(row[0])
            if case is None:
                case = cases[row[0]] = CaseData(row[0], int(match[1]), int(match[2]))
            bad = [col for col, value in zip(header, row) if not cell_ok(col, value)]
            if bad or len(row) != len(header):
                case.fail("V1", f"{where}: wrong or empty cell in {', '.join(bad) or 'extra columns'} "
                                "(numbers must be integers, text must be plain text)")
                continue
            key = (row[0], row[1])
            try:
                if previous is not None and key < previous:
                    case.fail("V1", f"{where}: rows must be sorted by case_id, then {header[1]}")
            except TypeError:
                pass
            previous = key
            if name == "cases":
                case.row = dict(zip(header, row))
                case.case_rows += 1
            else:
                case.sheets[name].append(tuple(row[1:]))
    return cases


def check_structure(case):
    """V1 for one case: its case_id, its row of the cases sheet, tier,
    scenario and the claims row."""
    fail = case.fail
    if not 0 <= case.no < spec.NUM_CASES:
        fail("V1", f"case_id: case number {case.no} is not 00 to 49")
    if case.case_rows != 1:
        fail("V1", f"cases: {case.case_rows} rows for this case, expected exactly 1")
        return False
    row = case.row
    if row["group_seed"] != case.seed or row["case_no"] != case.no:
        fail("V1", f"cases: group_seed {row['group_seed']} / case_no {row['case_no']} do not match case_id {case.id}")
    if row["tier"] != case.tier:
        fail("V1", f"cases: tier {row['tier']!r}, case {case.no} must be tier {case.tier}")
    if row["scenario"] != case.scenario:
        fail("V1", f"cases: scenario {row['scenario']}, case {case.no} must be scenario {case.scenario}")
    expected = 1 if case.tier == "S" else 0
    if len(case.sheets["claims"]) != expected:
        fail("V1", f"claims: {len(case.sheets['claims'])} rows, expected {expected} (claims are for tier S only)")
    return True


def validate(path, partial, say):
    """Checks one workbook and prints the result of every case. Returns True
    when the workbook is accepted."""
    workbook_errors, hidden = [], {}

    def fail_workbook(code, message):
        record_error(workbook_errors, hidden, code, message)

    say(f"Checking {path.replace(os.sep, '/')}")
    cases = load(path, fail_workbook)
    ordered = [cases[k] for k in sorted(cases)]
    for case in ordered:
        if not check_structure(case):
            continue
        for module in CASE_CHECKS:
            try:
                module.check(case, case.fail)
            except Exception as exc:  # broken data must be reported, not crash the validator
                case.fail("V1", f"{module.__name__}: could not finish ({type(exc).__name__}: {exc})")

    if not partial:
        if len(cases) != spec.NUM_CASES or sorted(c.no for c in ordered) != list(range(spec.NUM_CASES)):
            fail_workbook("V1", f"case list: {len(cases)} distinct case_ids, expected cases 00 to 49 exactly once")
        if len({c.seed for c in ordered}) > 1:
            fail_workbook("V1", "case list: the cases do not share one group seed")
        for module in WORKBOOK_CHECKS:
            try:
                module.check_workbook(ordered, fail_workbook)
            except Exception as exc:
                fail_workbook("V7", f"{module.__name__}: could not finish ({type(exc).__name__}: {exc})")

    passed = 0
    for case in ordered:
        if case.errors:
            say(f"  {case.id}  FAIL")
            show(case.errors, case.hidden, say)
        else:
            passed += 1
            say(f"  {case.id}  PASS")
    label = "Sheet layout and format" if partial else "Workbook rules (sheets, case list, variety rules)"
    say(f"  {label}: {'FAIL' if workbook_errors else 'PASS'}")
    show(workbook_errors, hidden, say)
    accepted = bool(ordered) and passed == len(ordered) and not workbook_errors
    say(f"  RESULT: {'ACCEPTED' if accepted else 'REJECTED'} ({passed} of {len(ordered)} cases PASS)")
    return accepted


def show(errors, hidden, say):
    for code, message in sorted(errors, key=lambda e: e[0]):
        say(f"        [{code}] {message}")
    for (code, prefix), count in sorted(hidden.items()):
        say(f"        [{code}] {prefix}: {count} more like this")


def main():
    parser = argparse.ArgumentParser(description="Validate the LIFELINE cases workbook.")
    parser.add_argument("workbook")
    parser.add_argument("--tests", help="folder with valid_*.xlsx and broken copies")
    parser.add_argument("--out", help="also write the report to this file")
    args = parser.parse_args()

    lines = []

    def say(text):
        print(text)
        lines.append(text)

    say("LIFELINE validator - Iteration 1 rules V1 to V8")
    say("")
    ok = validate(args.workbook, partial=False, say=say)

    if args.tests:
        results = []
        for name in sorted(os.listdir(args.tests)):
            if not name.endswith(".xlsx"):
                continue
            say("")
            expected = name.startswith("valid_")
            accepted = validate(os.path.join(args.tests, name), partial=True, say=say)
            results.append((name, expected, accepted))
        say("")
        say("Test copies:")
        for name, expected, accepted in results:
            verdict = "OK" if accepted == expected else "UNEXPECTED"
            say(f"  {name:<52} {'ACCEPTED' if accepted else 'REJECTED':<9} "
                f"(expected {'ACCEPTED' if expected else 'REJECTED'})  {verdict}")
        broken = [r for r in results if not r[1]]
        say(f"  Broken copies rejected: {sum(not a for _, _, a in broken)} of {len(broken)}")
        ok = ok and all(accepted == expected for _, expected, accepted in results)

    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
