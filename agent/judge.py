"""Judge it: what the slope does when you drop some of the five homes over 4,000 square feet.

The agent dropped all five together. The two groups pull the line in opposite directions, and the
all-five answer hides both.
"""

from .data import Fit, Home, big_homes, fit_price_on_area

EXPENSIVE_FROM = 700_000  # the two homes that sold for $745,000 and $755,000


def groups(homes: list[Home]) -> dict[str, frozenset[int]]:
    """The rows each option drops, keyed by option name."""
    big = big_homes(homes)
    partial = frozenset(h.row for h in big if h.condition == "Partial")
    expensive = frozenset(h.row for h in big if h.price >= EXPENSIVE_FROM)
    return {
        "keep-all": frozenset(),
        "drop-all-five": frozenset(h.row for h in big),
        "drop-partial-three": partial,
        "drop-expensive-two": expensive,
    }


def judge_fits(homes: list[Home]) -> dict[str, Fit]:
    return {name: fit_price_on_area(homes, drop) for name, drop in groups(homes).items()}
