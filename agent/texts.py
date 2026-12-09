"""The fixed text of the run: everything the harness and the user put in front of the model.

These strings are the same ones the lesson page (docs/agent-run.html) shows. Their lengths are what
the context accounting counts, so a character changed here changes every number downstream, and
tests/test_agent.py will fail until the page is updated to match.

The model's own replies (the reasoning, the final reply) are in agent/scripted_model.py.
"""

import json

PROMPT = "Audit the regression of price on area in data/ames.csv. Write a report a manager can act on."

SYSTEM = (
    "You are a coding agent working in the user's project folder. You act only by calling the tools "
    "listed. Follow the project rules in AGENTS.md. You may write your reasoning before you act. "
    "When the task is done, reply with a short summary and no tool call."
)

TOOLS = [
    {
        "name": "run_code",
        "description": "Run a shell command in the project folder (R, Quarto, file writes). Returns the printed output.",
        "input": {"command": "string"},
    },
    {
        "name": "skill",
        "description": "Load a saved skill by name. Its full steps are added to the context.",
        "input": {"name": "string"},
    },
    {
        "name": "agent",
        "description": "Hand a job to another agent with its own instructions. Returns its final message.",
        "input": {"job": "string"},
    },
]
TOOLS_TXT = json.dumps(TOOLS, indent=1)

SKILLS = (
    "Skills you can load (descriptions only):\n"
    "- quarto-slides: Use when turning a finished report into a short Quarto slide deck."
)

AGENTS = "\n".join(
    [
        "# AGENTS.md",
        "Goal: audit regressions on data/ames.csv. Write reports a manager can act on.",
        "Folders: data/ is read-only. Write only to reports/ and log.md.",
        "Tools: R and Quarto.",
        "Rules:",
        "- Name unusual rows. Never drop them silently.",
        "- Every number comes from code you can rerun.",
        "- Say how many homes each number is based on, and show the filter.",
        "Stop: when reports/fit-report.md exists and every number in it reruns.",
    ]
)

# The R script the model writes at step 8. The backslash-n in line 5 is two characters in R's source.
FIT_R = "\n".join(
    [
        'd <- read.csv("data/ames.csv")',
        "big <- d$area > 4000",
        "f_all <- lm(price ~ area, data = d)",
        "f_rest <- lm(price ~ area, data = d[!big, ])",
        r'show <- function(label, f) cat(sprintf("%s: n = %d, slope = %.3f, R-squared = %.3f\n",',
        '  label, nobs(f), coef(f)[["area"]], summary(f)$r.squared))',
        'show("all homes", f_all)',
        'show("filter area <= 4000", f_rest)',
    ]
)

# The before-stop hook the harness is configured with: a fixed command, not the model.
HOOK_CMD = "grep -q 'n = 2,930' reports/fit-report.md && grep -q 'filter' reports/fit-report.md && echo ok"


def call_text(command: str) -> str:
    """How a tool call is written into the context: structured text, never an action."""
    return json.dumps({"tool": "run_code", "arguments": {"command": command}}, indent=1)
