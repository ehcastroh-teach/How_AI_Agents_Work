# How AI Agents Work

An agent is not a smarter model. It is a plain program wrapped around a model: the program builds a context, calls the model, runs the tool call the reply asks for, adds the printed result to the context and calls the model again. This repo teaches that loop from the inside, on one real task you can rerun, and counts what the model reads at every call. It is written for practitioners and decision makers who use agents and want to know what happens between the prompt and the answer.

## Course map

Three parts, one repo. Part 1 is here. Parts 2 and 3 are planned and have no files yet.

| Part | Title | Status | What it covers |
|---|---|---|---|
| 1 | One agent run, step by step | available | One prompt, six model calls, 22 blocks of context. The loop in code, what each call reads, the permission gate and the stop hook, and a report that passes its own checks and still hides a result |
| 2 | The agent harness, layer by layer | planned | Everything the harness wraps around a prompt before the model sees it |
| 3 | Inside a skill | planned | What a skill adds to the context, and when |

## Learning Objectives

- Explain the agent loop: a model call, a tool call the model asks for, a result appended, the model called again
- Show that the model keeps nothing between calls, because the harness sends the whole context every time
- Count what each call reads and what the whole run sent, and say why the second number is about 3.4 times the first
- Place a permission gate and a before-stop hook in the loop, and say what each can and cannot catch
- Judge a report that met its own rules, by dropping different subsets of five unusual homes and comparing the slope

## Part 1: One agent run, step by step

| Order | Notebook | What it covers | Launch |
|---|---|---|---|
| 1 | `01_one_agent_run.ipynb` | Run a small agent loop on a real regression audit, read what the model reads at each call, test the gate and the hook, then judge the report (about 45 min) | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ehcastroh-teach/How_AI_Agents_Work/blob/main/01_one_agent_run.ipynb) |

The notebook and the `agent/` package use only the Python standard library, so nothing needs installing to read or run them. The Colab link opens the notebook; its first cell fetches the course files, and the author has not yet run all cells in Colab. Binder is not offered.

### What is in the repo

| Path | What it is |
|---|---|
| `agent/` | The agent loop and everything around it: `loop.py` (the while loop), `scripted_model.py` (a model that is a script), `shell.py` (the permission gate, an emulated shell and the stop hook), `accounting.py` (context sizes), `judge.py` (the four fits of notebook section 4), `data.py` (the data and a least-squares fit) |
| `01_one_agent_run.ipynb` | The notebook, saved with its outputs |
| `docs/agent-run.html` | The step-through lesson page: 14 steps, the context stack, the exact blocks. Open it in a browser after cloning. It is one file and runs offline |
| `data/ames.csv` | The Ames Housing data, 2,930 homes by 82 columns. See `data/DATA_NOTICE.md` |
| `tests/` | Pin every number the notebook and the lesson page quote |

### The scripted model and the emulated shell

The "model" is a function from the whole context to one reply, written as a script so the run is the same every time. It keeps nothing between calls: it finds where the run is by reading the context, and it builds the report from the fits printed in the context. Its reasoning text is written for the lesson and is not any real model's hidden reasoning.

The shell is an emulator. It recognises the five commands this run issues and computes their printed output in Python from the data. It does not execute R. The slopes, R-squared values and counts come from the data; the formatting copies what R prints. Any other command is refused with "command not found".

## How to Run

Install [`uv`](https://docs.astral.sh/uv/getting-started/installation/) for your system, then from the repo root:

```bash
uv sync
uv run jupyter lab
```

These commands are the same on Windows, macOS and Linux; `uv` downloads the pinned Python itself. No API keys are needed anywhere in this repo, so there is nothing to put in a `.env` file. If you already use Nix (Linux and macOS only), `nix develop` enters a shell with the same Python and runs `uv sync` for you.

Run the tests, which pin every number the notebook and the lesson page quote:

```bash
uv run pytest
uv run python scripts/check_dependencies.py
```

To re-execute the notebook and refresh its saved outputs: `uv run jupyter nbconvert --to notebook --execute --inplace 01_one_agent_run.ipynb`.

## Key Concepts Glossary

- **Agent** - a program that calls a model in a loop, running the tool calls the model asks for
- **Harness** - the plain program around the model: it builds the context, checks and runs tool calls, and decides when to stop
- **Context** - the list of blocks the model reads on one call: system prompt, tool definitions, skill lines, `AGENTS.md`, your prompt and everything added since
- **Tool call** - structured text in a reply that names a tool and its arguments; the model never runs it
- **Permission gate** - a fixed check on a tool call before anything runs
- **Before-stop hook** - a fixed command that runs when the model replies with no tool call, and can send the run back for another call
- **AGENTS.md** - the project's rules, written as instructions for the model: the harness reads the file and resends it on every call. It does not enforce anything; permissions come from the harness's own settings

## Further Reading

- Ames, Iowa: Alternative to the Boston Housing Data as an End of Semester Regression Project (De Cock, 2011)
- The tokenization course in this series, `Tokenization_Text_to_Numbers`, for what a token is and why about 4 characters per token is only an estimate

## Credits and Acknowledgements

Data: Dean De Cock, the Ames Housing dataset, Journal of Statistics Education 19(3), 2011. The lesson page uses the Zilla Slab, Source Serif 4 and Barlow Condensed fonts, each under the SIL Open Font License (see `docs/fonts/`).

---

## License

Code is licensed under MIT (see `LICENSE`). Lesson text, diagrams and images are licensed under CC BY 4.0 (see `LICENSE-CONTENT`). Third-party data and materials stay under their original terms, noted in Credits.

---

## Contact and feedback

These materials are actively maintained. Bug reports and suggestions belong on the relevant repository's issue tracker. For anything about the organization itself - new topics, collaboration, general feedback - reach out via web site or LinkedIn.

<div align="center">
  <img src="images/thumbnails/ehcastroh_teach_banner_flower.png" alt="ehcastroh" width="90" style="border-radius: 50%;" />

  <a href="https://www.ehcastroh.me">Web</a> · <a href="https://www.linkedin.com/in/ehcastroh/">LinkedIn</a>
</div>

<br>
