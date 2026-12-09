"""One agent run, step by step: a small deterministic agent loop and the numbers it produces.

    from agent import run_agent, scripted_model
    run = run_agent(scripted_model)
"""

from .accounting import (
    by_source,
    call_reads,
    context_after,
    final_context,
    sent_total,
    tokens,
)
from .data import Fit, Home, fit_price_on_area, load_homes, ols
from .judge import groups, judge_fits
from .loop import Block, Run, first_request, run_agent
from .scripted_model import scripted_model
from .shell import Shell, before_stop_hook, gate

__all__ = [
    "Block", "Fit", "Home", "Run", "Shell",
    "before_stop_hook", "by_source", "call_reads", "context_after", "final_context",
    "first_request", "fit_price_on_area", "gate", "groups", "judge_fits", "load_homes", "ols",
    "run_agent", "scripted_model", "sent_total", "tokens",
]
