"""Safety module: rules of three conditions over switches 1..safety_vars and a
planted switch setting that satisfies every rule."""


def generate(case):
    rng = case.rng("safety")
    m = case.size("switches", rng)
    lo, hi = ratio_band(case)
    r = rng.randint((lo * m + 9) // 10, (hi * m) // 10)
    planted = [rng.randint(0, 1) for _ in range(m)]
    rules = []
    while len(rules) < r:
        switches = rng.sample(range(1, m + 1), 3)
        lits = [s if rng.random() < 0.5 else -s for s in switches]
        # Keep only rules the planted setting satisfies.
        if any((lit > 0) == (planted[abs(lit) - 1] == 1) for lit in lits):
            rules.append(lits)
    return {
        "sheets": {
            "safety_rules": [(i, a, b, c) for i, (a, b, c) in enumerate(rules)],
            "safety_planted": [(s, planted[s - 1]) for s in range(1, m + 1)],
        },
        "fields": {"safety_vars": m},
    }


def ratio_band(case):
    """Rules per switch, in tenths. Variety rule 3: the 26 cases of tiers M
    and L take turns over three bands, giving 9 cases below 3.5, 9 from 3.5
    to 4.8 and 8 above 4.8. Tiers S and X use the full 2.0 to 6.0."""
    if case.tier in ("M", "L"):
        return ((26, 34), (36, 47), (49, 59))[(case.case_no - 20) % 3]
    return 20, 60
