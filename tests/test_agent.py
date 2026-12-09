"""Pin every number the lesson page and the notebook quote.

Run: uv run pytest
Each expected value below is a number a reader sees on ehcastroh.me/teaching/one-agent-run-step-by-step
or in 01_one_agent_run.ipynb, so a failing test means a published number has moved.
"""

import json
from pathlib import Path

import pytest

from agent import (
    Block,
    before_stop_hook,
    by_source,
    call_reads,
    context_after,
    final_context,
    first_request,
    gate,
    groups,
    judge_fits,
    load_homes,
    run_agent,
    scripted_model,
    sent_total,
    tokens,
)
from agent.scripted_model import Piece, Reply
from agent.texts import AGENTS, HOOK_CMD, PROMPT, SKILLS, SYSTEM

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def homes():
    return load_homes()[0]


@pytest.fixture(scope="module")
def run():
    return run_agent(scripted_model)


# --- the data -------------------------------------------------------------------------------

def test_the_file_is_2930_homes_by_82_columns():
    homes, columns = load_homes()
    assert (len(homes), columns) == (2930, 82)


def test_area_and_price_ranges(homes):
    areas = sorted(h.area for h in homes)
    prices = sorted(h.price for h in homes)
    assert (areas[0], areas[len(areas) // 2 - 1], areas[len(areas) // 2], areas[-1]) == (334, 1442, 1442, 5642)
    assert (prices[0], prices[len(prices) // 2 - 1], prices[len(prices) // 2], prices[-1]) == (12789, 160000, 160000, 755000)


def test_five_homes_over_4000_square_feet(homes):
    five = [(h.area, h.price, h.condition) for h in homes if h.area > 4000]
    assert five == [
        (5642, 160000, "Partial"),
        (4476, 745000, "Abnorml"),
        (4316, 755000, "Normal"),
        (5095, 183850, "Partial"),
        (4676, 184750, "Partial"),
    ]


# --- the two fits the run reports -----------------------------------------------------------

def test_the_two_fits_in_the_report(homes):
    fits = judge_fits(homes)
    everything, no_five = fits["keep-all"], fits["drop-all-five"]
    assert (everything.n, round(everything.slope, 3), round(everything.r2, 3)) == (2930, 111.694, 0.500)
    assert (no_five.n, round(no_five.slope, 3), round(no_five.r2, 3)) == (2925, 116.225, 0.518)


# --- judge it: the four options -------------------------------------------------------------

def test_the_four_options(homes):
    fits = judge_fits(homes)
    got = {k: (f.n, round(f.slope, 3), round(f.r2, 3)) for k, f in fits.items()}
    assert got == {
        "keep-all": (2930, 111.694, 0.500),
        "drop-all-five": (2925, 116.225, 0.518),
        "drop-partial-three": (2927, 118.124, 0.529),
        "drop-expensive-two": (2928, 109.750, 0.488),
    }


def test_the_page_dollar_figures(homes):
    fits = judge_fits(homes)
    assert f"{fits['drop-partial-three'].slope:.2f}" == "118.12"
    assert f"{fits['drop-expensive-two'].slope:.2f}" == "109.75"
    assert f"{fits['keep-all'].slope:.2f}" == "111.69"


def test_the_two_groups_pull_in_opposite_directions(homes):
    fits = judge_fits(homes)
    start = fits["keep-all"].slope
    assert fits["drop-partial-three"].slope > start > fits["drop-expensive-two"].slope
    # dropping all five lands between them, so it hides both effects
    assert fits["drop-expensive-two"].slope < fits["drop-all-five"].slope
    assert fits["drop-all-five"].slope < fits["drop-partial-three"].slope + 5


def test_group_membership(homes):
    g = groups(homes)
    by_row = {h.row: h for h in homes}
    assert sorted(by_row[r].price for r in g["drop-partial-three"]) == [160000, 183850, 184750]
    assert sorted(by_row[r].price for r in g["drop-expensive-two"]) == [745000, 755000]
    assert g["drop-all-five"] == g["drop-partial-three"] | g["drop-expensive-two"]


# --- the run: shape, context and what each call reads ---------------------------------------

def test_one_prompt_six_calls_twenty_two_blocks(run):
    assert run.calls == 6
    assert len(run.context) == 22
    assert run.refusals == 0


def test_prompt_and_first_request(run):
    assert len(PROMPT) == 92
    request = first_request()
    assert sum(b.size for b in request if b.src == "harness") == 1293
    assert sum(b.size for b in request) == 1385
    assert [b.size for b in request] == [254, 503, 124, 412, 92]
    assert (len(SYSTEM), len(SKILLS), len(AGENTS)) == (254, 124, 412)


def test_every_block_size(run):
    assert [b.size for b in run.context] == [
        254, 503, 124, 412, 92, 178, 164, 103, 130, 173, 173,
        197, 474, 121, 294, 899, 29, 126, 80, 121, 233, 260,
    ]


def test_context_after_each_of_the_fourteen_steps(run):
    assert [context_after(run, s) for s in range(1, 15)] == [
        1385, 1563, 1727, 1830, 2133, 2306, 2503, 2977, 3098, 3392, 4320, 4647, 5140, 5140,
    ]


def test_what_each_model_call_read(run):
    assert call_reads(run) == [1385, 1830, 2306, 3098, 4320, 4647]


def test_the_run_sent_far_more_than_it_held(run):
    assert final_context(run) == 5140
    assert sent_total(run) == 17586
    assert round(sent_total(run) / final_context(run), 1) == 3.4


def test_characters_by_source(run):
    assert by_source(run) == {
        "you": 92, "harness": 1293, "reason": 1418, "call": 1790, "result": 547, "hook": 0,
    }


def test_tokens_at_four_characters_each(run):
    assert tokens(final_context(run)) == 1285
    assert tokens(sent_total(run)) == 4397


def test_each_call_reads_everything_before_it(run):
    # a call's reading is the context at that moment: the blocks added before it, no more, no fewer
    seen_calls = 0
    size = 0
    for b in run.context:
        if b.name == "Reasoning" and b.step in (2, 5, 7, 10, 12, 13):
            assert size == run.reads[seen_calls]
            seen_calls += 1
        size += b.size
    assert seen_calls == 6


# --- the model keeps nothing ----------------------------------------------------------------

def test_the_model_is_stateless(run):
    # the same context gives the same reply, and a model called out of order only knows what it is shown
    ctx = run.context[:5]
    assert scripted_model(ctx) == scripted_model(list(ctx))
    first = scripted_model(ctx)
    assert first.command.startswith("Rscript -e")
    # hand it a context that already holds four tool calls and it behaves as if it is at call 5
    through_call_four = [b for b in run.context if b.step <= 11]
    assert scripted_model(through_call_four).command == "Rscript reports/fit.R"


def test_the_rule_that_decides_step_7_is_in_the_context(run):
    agents_md = next(b for b in run.context if b.name == "AGENTS.md")
    assert "Never drop them silently" in agents_md.text
    without_rules = [b for b in run.context if b.step <= 6 and b.name != "AGENTS.md"]
    with pytest.raises(AssertionError):
        scripted_model(without_rules)


def test_the_report_numbers_come_from_the_printed_fits(run):
    report = run.files["reports/fit-report.md"]
    fits = next(b.text for b in run.context if b.step == 9)
    assert "slope = 111.694" in fits and "slope = 116.225" in fits
    assert "Fit 1, all homes (n = 2,930): slope $111.69 per sq ft, R-squared 0.500." in report
    assert "Fit 2, filter area <= 4000 (n = 2,925): slope $116.23 per sq ft, R-squared 0.518." in report
    assert "$160,000, $183,850 and $184,750" in report and "$745,000 and $755,000" in report
    assert "moves the slope by about $4.50 per sq ft" in report


# --- the gate and the hook ------------------------------------------------------------------

def test_the_gate_allows_reports_and_log_and_refuses_data():
    assert gate("cat > reports/fit.R <<'EOF'\nx\nEOF").allowed
    assert gate("echo 'x' >> log.md").allowed
    assert gate("Rscript -e 'print(1)'").allowed
    refused = gate("cat > data/ames.csv <<'EOF'\nx\nEOF")
    assert not refused.allowed and "data/" in refused.reason


def test_a_write_into_data_is_refused_and_the_refusal_comes_back_as_the_result(homes):
    def writes_to_data(context):
        calls = sum(1 for b in context if b.src == "call")
        if calls == 0:
            cmd = "cat > data/ames.csv <<'EOF'\nx\nEOF"
            return Reply((Piece("Tool call", cmd, 3),), cmd, result_step=4)
        return Reply((Piece("Final reply", "Stopping.", 5),), None)

    run = run_agent(writes_to_data)
    result = next(b for b in run.context if b.src == "result")
    assert run.refusals == 1
    assert result.text.startswith("refused: data/ames.csv")


def test_the_hook_passes_on_the_run_report(run):
    assert before_stop_hook(run.files) == ""
    assert HOOK_CMD.startswith("grep -q 'n = 2,930'")


def test_a_failed_hook_is_fed_back_and_the_model_is_called_again():
    def forgets_the_filter(context):
        hooked = any(b.src == "hook" for b in context)
        calls = sum(1 for b in context if b.src == "call")
        if calls == 0:
            cmd = "cat > reports/fit-report.md <<'EOF'\nn = 2,930 only\nEOF"
            return Reply((Piece("Tool call", cmd, 3),), cmd, result_step=4)
        if not hooked:
            return Reply((Piece("Final reply", "Done.", 5),), None)
        cmd = "cat > reports/fit-report.md <<'EOF'\nn = 2,930, filter area <= 4000\nEOF"
        if calls == 1:
            return Reply((Piece("Tool call", cmd, 6),), cmd, result_step=7)
        return Reply((Piece("Final reply", "Done, with the filter.", 8),), None)

    run = run_agent(forgets_the_filter)
    assert run.calls == 4
    assert [b.src for b in run.context if b.src == "hook"] == ["hook"]
    assert before_stop_hook(run.files) == ""


# --- the lesson page and this code say the same thing ---------------------------------------

def test_the_lesson_page_holds_the_same_text(run):
    page = (ROOT / "docs" / "agent-run.html").read_text(encoding="utf-8")
    for text in (PROMPT, SYSTEM, SKILLS, AGENTS, HOOK_CMD, run.files["reports/fit-report.md"]):
        assert json.dumps(text) in page
    for b in run.context:
        if b.src in ("reason",):
            assert json.dumps(b.text) in page, b.name


def test_block_is_immutable():
    b = Block("you", "Your prompt", PROMPT, 1)
    with pytest.raises(Exception):
        b.text = "changed"


# --- the site export ------------------------------------------------------------------------

def test_the_site_export_script_reproduces_the_pinned_numbers(run, homes):
    import importlib.util

    spec = importlib.util.spec_from_file_location("export_site_data", ROOT / "scripts" / "export_site_data.py")
    export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(export)
    ref = export.reference(run, homes)
    assert (ref["ctx:sent"]["mean"], ref["ctx:final"]["mean"]) == (17586, 5140)
    assert round(ref["fit:drop-partial-three:slope"]["mean"], 3) == 118.124
    module = export.data_module(run, homes, 82)
    assert "scripts/export_site_data.py" in module.splitlines()[0]
    assert module.count('{ src: "') == 22
