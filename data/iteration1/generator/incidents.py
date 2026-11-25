"""Incidents module: the alarm stream (arrival tick and priority 1 to 10)."""

# Chance of each priority 1..10. In the earthquake most calls are urgent.
CALM = (12, 12, 11, 11, 10, 10, 9, 9, 8, 8)
URGENT = (3, 3, 4, 5, 8, 10, 14, 16, 18, 19)


def generate(case):
    rng = case.rng("incidents")
    n = case.size("alarms", rng)
    quake = case.signature and case.scenario == 2
    urban = case.signature and case.scenario == 4
    for _ in range(500):
        ticks = pick_ticks(rng, n, (1.55, 1.75) if urban else (1.25, 1.75))
        alarms = [[t, rng.choices(range(1, 11), URGENT if quake else CALM)[0]] for t in ticks]
        if quake:
            add_aftershocks(rng, alarms, ticks[-1])
        # At least 6 distinct priorities, including 1.
        for pos, p in zip(rng.sample(range(n), 6), [1] + rng.sample(range(2, 11), 5)):
            alarms[pos][1] = p
        # Mountain Earthquake: mean priority at least 6.0.
        if not quake or sum(p for _, p in alarms) >= 6 * n:
            break
    else:
        raise RuntimeError(f"{case.case_id}: mean priority below 6")
    alarms.sort(key=lambda a: a[0])
    return {"sheets": {"incidents": [(i + 1, t, p) for i, (t, p) in enumerate(alarms)]}}


def pick_ticks(rng, n, rate_range):
    """Arrival ticks from 0 to T - 1 with n / T between 1.2 and 1.8 (and at
    least 1.5 in the urban flood): the first alarm comes at tick 0 and the
    last at tick T - 1."""
    while True:
        T = max(1, round(n / rng.uniform(*rate_range)))
        if 5 * n >= 6 * T and 5 * n <= 9 * T and (rate_range[0] < 1.5 or 2 * n >= 3 * T):
            break
    return sorted([0, T - 1] + [rng.randrange(T) for _ in range(n - 2)])


def add_aftershocks(rng, alarms, last_tick):
    """Bursts of urgent calls follow each aftershock: 30% to 50% of the
    alarms move to the 3 ticks after one of a few aftershocks."""
    shocks = [rng.randint(0, last_tick) for _ in range(rng.randint(2, 5))]
    for alarm in rng.sample(alarms[1:-1], round(rng.uniform(0.3, 0.5) * (len(alarms) - 2))):
        alarm[0] = min(last_tick, rng.choice(shocks) + rng.randint(0, 2))
        alarm[1] = rng.randint(8, 10)
