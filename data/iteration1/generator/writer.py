"""Writes the 20 sheets of cases.xlsx in the layout of Section 3."""

from openpyxl import Workbook

from common import SHEETS


def write_workbook(path, rows_by_sheet):
    """rows_by_sheet maps a sheet name to its data rows (case_id first).

    Rows are sorted by case_id, then by the second column; the sort is stable,
    so rows that tie keep the order in which the module produced them.
    Integers stay integers and text stays text; no formulas, no merged cells,
    no empty rows and no extra sheets.
    """
    wb = Workbook(write_only=True)
    for name, header in SHEETS.items():
        ws = wb.create_sheet(name)
        ws.append(header)
        rows = sorted(rows_by_sheet.get(name, []), key=lambda r: (r[0], r[1]))
        for row in rows:
            for value in row:
                # bool is a subclass of int; Excel would store it as TRUE/FALSE.
                if isinstance(value, bool) or not isinstance(value, (int, str)):
                    raise TypeError(f"{name}: cell {value!r} must be int or str")
            ws.append(list(row))
    wb.save(path)
