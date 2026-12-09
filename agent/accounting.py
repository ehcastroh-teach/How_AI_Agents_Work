"""Context accounting: what the model holds, what it reads on each call, what the run sent in all.

Sizes are characters, because that is what a plain program can count without a tokenizer. The
lesson turns characters into tokens at about 4 characters per token, which is an estimate (the
tokenization course measures the real rate for English prose at about 4.5).
"""

import math

from .loop import Block, Run

SOURCES = ("you", "harness", "reason", "call", "result", "hook")
CHARS_PER_TOKEN = 4  # the lesson's estimate, not a measurement


def tokens(chars: int) -> int:
    """About how many tokens `chars` characters are, rounding halves up."""
    return math.floor(chars / CHARS_PER_TOKEN + 0.5)


def context_after(run: Run, step: int) -> int:
    """Characters in the context once every block up to and including `step` has been added."""
    return sum(b.size for b in run.context if b.step <= step)


def blocks_after(run: Run, step: int) -> list[Block]:
    return [b for b in run.context if b.step <= step]


def final_context(run: Run) -> int:
    return sum(b.size for b in run.context)


def call_reads(run: Run) -> list[int]:
    """Characters each model call read: the whole context at that moment."""
    return list(run.reads)


def sent_total(run: Run) -> int:
    """Characters sent to the model across the whole run: every call rereads everything."""
    return sum(run.reads)


def by_source(run: Run, step: int | None = None) -> dict[str, int]:
    """Characters by who put them in the context, after `step` (default: the whole run)."""
    last = max(b.step for b in run.context) if step is None else step
    totals = dict.fromkeys(SOURCES, 0)
    for b in blocks_after(run, last):
        totals[b.src] += b.size
    return totals
