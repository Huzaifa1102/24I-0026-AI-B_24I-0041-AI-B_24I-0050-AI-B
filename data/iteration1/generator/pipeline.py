"""Pipeline module: matrix dimensions of the signal-processing chain and the
drum prices. On tier S also the exhaustive-search claim drum_opt."""


def generate(case):
    rng = case.rng("pipeline")
    stages = case.size("stages", rng)
    dims = [rng.randint(2, 100) for _ in range(stages + 1)]
    length = case.size("drum", rng)
    prices = drum_prices(rng, length)
    result = {"sheets": {
        "pipeline_dims": [(i, d) for i, d in enumerate(dims)],
        "drum_prices": [(j, prices[j - 1]) for j in range(1, length + 1)],
    }}
    if case.tier == "S":
        result["claims"] = {"drum_opt": best_cut(prices, length)}
    return result


def drum_prices(rng, length):
    """A price per metre between 1 and 3 with +-25% noise on every length,
    capped at 500, so long pieces are worth less per metre and the best cut
    is not obvious. Redrawn in the unlikely case that every price is
    proportional to its length."""
    while True:
        rate = rng.uniform(1.0, 3.0)
        prices = [min(500, max(1, round(j * rate * rng.uniform(0.75, 1.25))))
                  for j in range(1, length + 1)]
        if any(prices[j - 1] != j * prices[0] for j in range(2, length + 1)):
            return prices


def best_cut(prices, length):
    """Exhaustive search over every way to cut the drum (each multiset of
    piece lengths, listed in non-increasing order, is visited once)."""
    best = 0

    def cut(remaining, largest, total):
        nonlocal best
        if remaining == 0:
            best = max(best, total)
            return
        for piece in range(min(remaining, largest), 0, -1):
            cut(remaining - piece, piece, total + prices[piece - 1])

    cut(length, length, 0)
    return best
