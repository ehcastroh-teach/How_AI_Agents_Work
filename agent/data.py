"""The Ames home-sales data and the one regression the run audits: price on living area.

Plain standard-library Python, so the numbers need nothing installed. `ols` is the closed-form
least-squares line for one predictor, which is what R's lm(price ~ area) computes.
"""

import csv
import statistics
from dataclasses import dataclass
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ames.csv"
BIG_AREA = 4000  # the lesson's threshold: homes over 4,000 square feet are "unusual"


@dataclass(frozen=True)
class Home:
    row: int  # 0-based position in the file
    area: int  # living area, square feet
    price: int  # sale price, dollars
    condition: str  # Sale.Condition: Normal, Partial, Abnorml, ...


@dataclass(frozen=True)
class Fit:
    n: int
    slope: float  # dollars per square foot
    intercept: float
    r2: float


def load_homes(path: Path = DATA_PATH) -> tuple[list[Home], int]:
    """Return every home and the number of columns in the file (82)."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        homes = [
            Home(i, int(r["area"]), int(r["price"]), r["Sale.Condition"])
            for i, r in enumerate(reader)
        ]
        return homes, len(reader.fieldnames)


def ols(x: list[float], y: list[float]) -> Fit:
    """Least squares of y on x with an intercept, in closed form."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    syy = sum((b - my) ** 2 for b in y)
    slope = sxy / sxx
    return Fit(n=n, slope=slope, intercept=my - slope * mx, r2=sxy * sxy / (sxx * syy))


def fit_price_on_area(homes: list[Home], drop: frozenset[int] = frozenset()) -> Fit:
    """Fit price on area over every home whose row is not in `drop`."""
    kept = [h for h in homes if h.row not in drop]
    return ols([h.area for h in kept], [h.price for h in kept])


def big_homes(homes: list[Home]) -> list[Home]:
    return [h for h in homes if h.area > BIG_AREA]


def column_summary(values: list[int]) -> tuple[int, int, int]:
    """Minimum, median and maximum, as whole numbers (the medians here are whole)."""
    return min(values), int(statistics.median(values)), max(values)
