"""Variety rule 4 (V7): no two cases are equal in any module of size 8 or
more. A module is the group of sheets of Section 4.2; its size is its number
of rows."""

MODULES = {
    "crates": ["crates"],
    "network": ["locations", "roads", "waves"],
    "radio": ["radio_log", "radio_patterns", "radio_reports"],
    "windows": ["windows"],
    "incidents": ["incidents"],
    "tour": ["sites", "tour"],
    "pipeline": ["pipeline_dims", "drum_prices"],
    "sensors": ["sensor_edges", "sensor_cover"],
    "safety": ["safety_rules", "safety_planted"],
    "rations": ["rations"],
}


def check_workbook(cases, fail):
    for module, sheets in MODULES.items():
        seen = {}
        for case in cases:
            content = tuple(tuple(case.sheets[s]) for s in sheets)
            if sum(len(rows) for rows in content) < 8:
                continue
            if content in seen:
                fail("V7", f"variety rule 4: cases {seen[content]} and {case.id} have the same {module} module")
            else:
                seen[content] = case.id
