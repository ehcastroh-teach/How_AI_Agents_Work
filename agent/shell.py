"""The harness side of a tool call: the permission gate, then a small emulated shell.

The model never runs anything. It emits a tool call (text). The harness reads the call, the gate
checks the paths, and only then does anything execute. A real harness would hand the command to a
container running R. This one is an emulator: it recognises the five commands the lesson's run
issues and computes their printed output in Python from the data. Any other command is refused
with "command not found", which is also what a sandbox would say about a program it does not have.
"""

import re
from dataclasses import dataclass, field

from .data import BIG_AREA, Home, big_homes, column_summary, fit_price_on_area
from .texts import FIT_R, HOOK_CMD

# The harness's own permission rules for this project: writes go to reports/ and log.md, data/ is read-only.
# AGENTS.md asks the model for the same thing, but only as text it reads. These rules are what enforces it.
WRITABLE = ("reports/", "log.md")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def gate(command: str) -> Decision:
    """The permission gate: the harness's own rules, not AGENTS.md. data/ is read-only; writes go to reports/ and log.md only."""
    targets = re.findall(r"(?:cat >|>>)\s*(\S+)", command)
    for path in targets:
        if not path.startswith(WRITABLE[0]) and path != WRITABLE[1]:
            return Decision(False, f"{path} is outside reports/ and log.md; data/ is read-only")
    if targets:
        return Decision(True, "writes " + " and ".join(targets) + ": allowed")
    return Decision(True, "only reads data/: allowed")


def format_fit(label: str, n: int, slope: float, r2: float) -> str:
    """One line of the script's printed output, as R's sprintf would print it."""
    return f"{label}: n = {n}, slope = {slope:.3f}, R-squared = {r2:.3f}"


@dataclass
class Shell:
    homes: list[Home]
    columns: int
    files: dict[str, str] = field(default_factory=dict)  # the project folder's writable files

    def run(self, command: str) -> str:
        """Run one command and return what it prints."""
        heredoc = re.match(r"cat > (\S+) <<'EOF'\n(.*?)\nEOF(?:\n(.*))?$", command, re.S)
        if heredoc:
            path, body, rest = heredoc.groups()
            self.files[path] = body
            return self.run(rest) if rest else "(command finished, no output)"
        if command.startswith("echo ") and ">> log.md" in command:
            line = re.match(r"echo '(.*)' >> log.md$", command, re.S).group(1)
            self.files["log.md"] = self.files.get("log.md", "") + line + "\n"
            return "(command finished, no output)"
        if command == "Rscript reports/fit.R":
            if self.files.get("reports/fit.R") != FIT_R:
                return "Rscript: reports/fit.R is not the script this emulator knows"
            return self._fit_script()
        if command.startswith("Rscript -e") and "print(dim(d))" in command:
            return self._dim_and_summary()
        if command.startswith("Rscript -e") and "d$area > 4000" in command:
            return self._big_homes_table()
        return "command not found: this emulated shell does not know that command"

    def _dim_and_summary(self) -> str:
        amin, amed, amax = column_summary([h.area for h in self.homes])
        pmin, pmed, pmax = column_summary([h.price for h in self.homes])
        return (
            f"[1] {len(self.homes)}   {self.columns}\n"
            f"  area:  min {amin:<7}median {amed:<8}max {amax}\n"
            f"  price: min {pmin:<7}median {pmed:<8}max {pmax}"
        )

    def _big_homes_table(self) -> str:
        rows = [f"  {'area':>4} {'price':>6} {'Sale.Condition':>14}"]
        for h in big_homes(self.homes):
            rows.append(f"  {h.area:>4} {h.price:>6} {h.condition:>14}")
        return "\n".join(rows)

    def _fit_script(self) -> str:
        """What reports/fit.R prints: the fit on all homes, then on homes with area <= 4000."""
        everything = fit_price_on_area(self.homes)
        rest = fit_price_on_area(self.homes, frozenset(h.row for h in big_homes(self.homes)))
        return (
            format_fit("all homes", everything.n, everything.slope, everything.r2)
            + "\n"
            + format_fit(f"filter area <= {BIG_AREA}", rest.n, rest.slope, rest.r2)
        )


def before_stop_hook(files: dict[str, str]) -> str:
    """The hook command (texts.HOOK_CMD) in Python: both greps, then echo ok.

    Returns "" when the check passes, so nothing is fed back and the run ends. Returns a failure
    message when it fails, which the harness adds to the context as a new block.
    """
    report = files.get("reports/fit-report.md", "")
    if "n = 2,930" in report and "filter" in report:
        return ""
    return (
        f"Before-stop check failed: `{HOOK_CMD}` did not print ok. "
        "Name n and the filter in reports/fit-report.md."
    )
