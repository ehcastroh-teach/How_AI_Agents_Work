"""The notebook's saved outputs are current, and the notebook runs top to bottom without error.

The first test reads the saved outputs, so a stale notebook (code changed, outputs not) fails it
without needing a kernel. The second executes the notebook in a fresh kernel and checks the same
numbers, which is what the launch links (Colab, Binder) rely on.
"""

from pathlib import Path

import nbformat
import pytest

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "01_one_agent_run.ipynb"

# Every number the notebook prints that the lesson page also quotes.
EXPECTED = [
    "2,930 homes, 82 columns",
    "model calls: 6   blocks in the context: 22",
    "harness blocks: 1,293 characters",
    "your prompt   : 92 characters",
    "final context : 5,140 characters (about 1,285 tokens)",
    "sent in total : 17,586 characters (about 4,397 tokens)",
    "3.4 times what the run ended up holding",
    "keep-all                    0  2,930   111.694      0.500",
    "drop-all-five               5  2,925   116.225      0.518",
    "drop-partial-three          3  2,927   118.124      0.529",
    "drop-expensive-two          2  2,928   109.750      0.488",
    "REFUSED  cat > data/ames.csv",
]


def stream_text(nb) -> str:
    out = []
    for cell in nb.cells:
        if cell.cell_type != "code":
            continue
        for o in cell.get("outputs", []):
            assert o.output_type != "error", o
            if o.output_type == "stream":
                out.append(o.text)
    return "\n".join(out)


def test_saved_outputs_hold_the_lessons_numbers():
    nb = nbformat.read(NOTEBOOK, as_version=4)
    text = stream_text(nb)
    for line in EXPECTED:
        assert line in text, line
    assert all(c.execution_count for c in nb.cells if c.cell_type == "code")


def test_notebook_runs_top_to_bottom():
    from nbconvert.preprocessors import ExecutePreprocessor

    nb = nbformat.read(NOTEBOOK, as_version=4)
    ExecutePreprocessor(timeout=120, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(ROOT)}})
    text = stream_text(nb)
    for line in EXPECTED:
        assert line in text, line


def test_no_launch_cell_needs_a_package_install():
    nb = nbformat.read(NOTEBOOK, as_version=4)
    code = "\n".join(c.source for c in nb.cells if c.cell_type == "code")
    assert "pip install" not in code and "%pip" not in code
