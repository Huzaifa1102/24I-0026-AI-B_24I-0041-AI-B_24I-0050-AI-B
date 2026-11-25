"""Rations module: ration quantities and a planted selection whose values add
up exactly to rations_target, so a solution exists by construction."""


def generate(case):
    rng = case.rng("rations")
    n = case.size("rations", rng)
    values = [rng.randint(1, 1000) for _ in range(n)]
    planted = set(rng.sample(range(n), rng.randint(max(1, n // 4), max(1, n // 2))))
    rows = [(i, values[i], 1 if i in planted else 0) for i in range(n)]
    return {"sheets": {"rations": rows},
            "fields": {"rations_target": sum(values[i] for i in planted)}}
