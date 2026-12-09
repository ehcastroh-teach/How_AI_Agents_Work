"""The agent loop: a plain program that calls a model, runs its tool calls and calls it again.

Read run_agent from the top. Everything the lesson says about an agent is in its while loop:

* `model(context)` is handed the whole list every time, and nothing else. It keeps no memory.
* A tool call is text. The harness, not the model, checks it at the gate and runs it.
* Only the printed output comes back, and it is appended to the same list.
* A reply with no tool call is the model asking to stop. A fixed hook decides whether it may.
"""

from dataclasses import dataclass

from .data import Home, load_homes
from .shell import Shell, before_stop_hook, gate
from .texts import AGENTS, PROMPT, SKILLS, SYSTEM, TOOLS_TXT


@dataclass(frozen=True)
class Block:
    """One piece of the context. `src` says who put it there; `step` is the lesson step (1 to 14)."""

    src: str  # you, harness, reason, call, result, hook
    name: str
    text: str
    step: int

    @property
    def size(self) -> int:
        return len(self.text)


@dataclass
class Run:
    context: list[Block]
    reads: list[int]  # characters each model call read, in call order
    files: dict[str, str]
    refusals: int = 0
    stopped_by: str = "reply with no tool call, hook passed"

    @property
    def calls(self) -> int:
        return len(self.reads)


def first_request() -> list[Block]:
    """What the harness puts in the context before the first model call (step 1)."""
    return [
        Block("harness", "System prompt", SYSTEM, 1),
        Block("harness", "Tool definitions", TOOLS_TXT, 1),
        Block("harness", "Skill descriptions", SKILLS, 1),
        Block("harness", "AGENTS.md", AGENTS, 1),
        Block("you", "Your prompt", PROMPT, 1),
    ]


def run_agent(model, homes: list[Home] | None = None, columns: int = 82, max_calls: int = 20) -> Run:
    if homes is None:
        homes, columns = load_homes()
    shell = Shell(homes, columns)
    context = first_request()
    run = Run(context, [], shell.files)
    while run.calls < max_calls:
        run.reads.append(sum(b.size for b in context))  # the model reads everything, every call
        reply = model(context)
        for piece in reply.pieces:
            src = {"Tool call": "call"}.get(piece.name, "reason")
            context.append(Block(src, piece.name, piece.text, piece.step))
        if reply.command is None:  # no tool call: the model wants to stop
            problem = before_stop_hook(shell.files)  # a fixed command, not the model
            if not problem:
                return run
            context.append(Block("hook", "Hook feedback", problem, reply.pieces[-1].step))
            continue
        decision = gate(reply.command)  # paths checked against the harness's permission rules, not AGENTS.md
        if decision.allowed:
            output = shell.run(reply.command)
        else:
            run.refusals += 1
            output = f"refused: {decision.reason}"
        context.append(Block("result", "Tool result", output, reply.result_step))  # only printed text comes back
    run.stopped_by = f"gave up after {max_calls} model calls"
    return run
