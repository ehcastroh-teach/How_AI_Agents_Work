"""The scripted "model": a function from the whole context to one reply.

It stands in for a real language model so that the run is the same every time. Two properties are
kept honest:

1. It is stateless. It keeps nothing between calls. It finds out where the run is by reading the
   context it is given (how many tool calls the context already holds), exactly as a real model
   must, because the harness sends it everything every time.
2. It reads the numbers it writes. The report at call 4 is built from the fits printed in the
   context, not from the data, so the model "knows" only what an earlier block told it.

The reasoning text is written for the lesson: it shows the kind of text a model writes before it
acts, not any real model's hidden reasoning.
"""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .texts import FIT_R, call_text


@dataclass(frozen=True)
class Piece:
    """One block of the reply. `step` is the lesson step it belongs to (1 to 14)."""

    name: str  # "Reasoning", "Tool call" or "Final reply"
    text: str
    step: int


@dataclass(frozen=True)
class Reply:
    pieces: tuple[Piece, ...]
    command: str | None  # the run_code command, or None when the model wants to stop
    result_step: int = 0  # the step the tool result is shown at


def _round2(text: str) -> str:
    """Round a printed slope to cents the way a person does, halves up."""
    return str(Decimal(text).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _last_result(context, needle: str) -> str:
    for block in reversed(context):
        if block.src == "result" and needle in block.text:
            return block.text
    raise LookupError(f"no earlier tool result contains {needle!r}")


def _write_report(context) -> str:
    fits = _last_result(context, "all homes: n = ")
    m1 = re.search(r"all homes: n = (\d+), slope = ([\d.]+), R-squared = ([\d.]+)", fits)
    m2 = re.search(r"area <= 4000: n = (\d+), slope = ([\d.]+), R-squared = ([\d.]+)", fits)
    n1, s1, r1 = int(m1[1]), m1[2], m1[3]
    n2, s2, r2 = int(m2[1]), m2[2], m2[3]
    rows = _last_result(context, "Sale.Condition").splitlines()[1:]
    homes = [(int(r.split()[1]), r.split()[2]) for r in rows]  # (price, sale condition)
    partial = [f"${p:,}" for p, c in homes if c == "Partial"]
    others = [f"${p:,}" for p, c in homes if c != "Partial"]
    moved = round(abs(float(_round2(s2)) - float(_round2(s1))) * 2) / 2  # to the nearest half dollar
    return "\n".join(
        [
            "# Audit: sale price on living area, Ames (data/ames.csv)",
            f"Use about ${round(float(s1))} per sq ft as a rough guide across the town, not as the price of any one home.",
            "",
            f"Fit 1, all homes (n = {n1:,}): slope ${_round2(s1)} per sq ft, R-squared {r1}.",
            f"Fit 2, filter area <= 4000 (n = {n2:,}): slope ${_round2(s2)} per sq ft, R-squared {r2}.",
            "",
            "Unusual rows, named and kept in Fit 1: five homes over 4,000 sq ft. Three are partial sales at "
            f"{partial[0]}, {partial[1]} and {partial[2]}. Two sold for {others[0]} and {others[1]}. "
            f"Leaving them out moves the slope by about ${moved:.2f} per sq ft.",
            "",
            "Limits: no homes were held out, so prediction error is unknown. The slope describes this "
            "sample; it is not the effect of adding space to a home.",
            "Rerun: Rscript reports/fit.R",
        ]
    )


def scripted_model(context) -> Reply:
    """Return the next reply for this context. Same context in, same reply out."""
    calls_so_far = sum(1 for b in context if b.src == "call")

    if calls_so_far == 0:
        return Reply(
            (
                Piece("Reasoning", "The goal is an audit report from data/ames.csv. I should look at the data before I fit anything: its size, and the range of area and price. Plan: look, fit, check, write, verify.", 2),
                Piece("Tool call", call_text("Rscript -e 'd <- read.csv(\"data/ames.csv\"); print(dim(d)); print(summary(d[, c(\"area\", \"price\")]))'"), 3),
            ),
            "Rscript -e 'd <- read.csv(\"data/ames.csv\"); print(dim(d)); print(summary(d[, c(\"area\", \"price\")]))'",
            result_step=4,
        )

    if calls_so_far == 1:
        cmd = "Rscript -e 'd <- read.csv(\"data/ames.csv\"); print(d[d$area > 4000, c(\"area\", \"price\", \"Sale.Condition\")])'"
        return Reply(
            (
                Piece("Reasoning", "The largest area is 5,642 sq ft against a median of 1,442. Homes that large could pull the line. List every home over 4,000 sq ft.", 5),
                Piece("Tool call", call_text(cmd), 5),
            ),
            cmd,
            result_step=6,
        )

    if calls_so_far == 2:
        # The rule that decides this step is in the context: AGENTS.md was loaded at step 1 and is sent again.
        assert any("Never drop them silently" in b.text for b in context), "AGENTS.md is not in the context"
        cmd = "cat > reports/fit.R <<'EOF'\n" + FIT_R + "\nEOF\nRscript reports/fit.R"
        return Reply(
            (
                Piece("Reasoning", "Three huge homes at low prices are partial sales. They could pull the line down. AGENTS.md says unusual rows are named, not removed silently. I will fit with them and without them, and report both.", 7),
                Piece("Tool call", call_text(cmd), 8),
            ),
            cmd,
            result_step=9,
        )

    if calls_so_far == 3:
        cmd = (
            "cat > reports/fit-report.md <<'EOF'\n"
            + _write_report(context)
            + "\nEOF\necho 'wrote fit-report.md: fits with and without 5 homes over 4,000 sq ft' >> log.md"
        )
        return Reply(
            (
                Piece("Reasoning", "The slope moves by about 4.5 dollars per square foot and R-squared by about 0.02. The five homes matter a little, not a lot. The report should say that, name the homes, show both fits with n and the filter, and list what I did not check: no held-out homes, and the slope is not a causal effect.", 10),
                Piece("Tool call", call_text(cmd), 11),
            ),
            cmd,
            result_step=11,
        )

    if calls_so_far == 4:
        return Reply(
            (
                Piece("Reasoning", "The report is written, but AGENTS.md says every number must rerun. Rerun the script and compare its output with fit-report.md.", 12),
                Piece("Tool call", call_text("Rscript reports/fit.R"), 12),
            ),
            "Rscript reports/fit.R",
            result_step=12,
        )

    return Reply(
        (
            Piece("Reasoning", "The rerun prints 111.694 and 116.225, with R-squared 0.500 and 0.518. fit-report.md says $111.69, $116.23, 0.500 and 0.518: they match after rounding. The report lists its limits. The stop rule is met, so I reply without a tool call.", 13),
            Piece("Final reply", "Done. reports/fit-report.md is written. Both fits are reported (n = 2,930, and n = 2,925 with filter area <= 4000), and the five homes over 4,000 sq ft are named. A rerun of reports/fit.R matches every number. Limits listed: no held-out check, no causal claim.", 13),
        ),
        None,
    )
