---
title: Getting started
description: Read a notebook, make an atomic edit, and inspect its execution evidence.
order: -2
---

Use nbskill from an agent's Python session to work with notebook source while keeping explanations, cell identities, and outputs together. Start with the [installation instructions](index.ipynb#install), then load the public API:

```python
from nbskill.skill import *
```

## Find the relevant source

A generated Python module belongs to its source notebook. `generated_owner` returns that notebook, or `None` for a handwritten module. Use `nb_map` for the project outline and `symbol_context` for a definition with its explanation, examples, callers, and execution freshness:

```python
owner = generated_owner("nbskill/work.py")
project = nb_map("nbs")
story = symbol_context("edit_nb", scope="nbs")
story
```

These paths refer to a checkout of nbskill. In another project, pass that project's package and notebook paths. [Context search](03_context.ipynb) explains chapter selection and notebook searches. [Project graph](02_graph.ipynb) covers architecture, affected callers, and dependency paths.

## Create a small notebook

`create_nb` accepts a text specification with separate Markdown and code cells. This example writes a new notebook in the current directory and refuses to replace an existing file:

```python
spec = r'''%%markdown
## Double
---
%%markdown
`double` multiplies a number by two.
---
%%code
def double(x): return x * 2
---
%%code
double(21)'''

created = create_nb("double.ipynb", spec, title="Double a number")
created
```

The result includes the notebook's cell IDs and chapters. To convert an existing handwritten Python module instead, use `py_to_nb("module.py")`. Generated modules with an existing source notebook are protected against accidental conversion. See [Creating notebooks](05_work.ipynb#creating-notebooks) and [Converting Python files](05_work.ipynb#converting-python-files-to-notebooks).

## Preview and apply one edit

Read the current cell before choosing an edit. In this example, the last cell came from the notebook we just created:

```python
cell_id = created.cell_ids[-1]
ops = [dict(op="replace_text", cell_id=cell_id,
            old="double(21)", new="double(6)")]
preview = edit_nb(created.path, ops, dry_run=True)
preview
```

Inspect the diff, then apply the same batch:

```python
change = edit_nb(created.path, ops)
change
```

`edit_nb` validates the complete batch before writing. A missing text match, ambiguous cell ID prefix, or stale `expected_hash` rejects the edit. Changed code cells lose their saved outputs. The supported operations are `replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, and `move_cell`. See [Atomic notebook edits](05_work.ipynb#atomic-notebook-edits).

## Execute and inspect the result

`exec_nb` runs code and saves its outputs by default. It executes ordinary Python with the session's permissions; run notebooks whose code you trust.

```python
run = exec_nb(created.path)
run
```

The final output is `12`. Inspect `run.ok`, `run.outputs`, and `run.failure` programmatically. A failure includes its cell ID, exception, and traceback. Execution stops at the first failing cell.

Use `chapter="Double"` to execute from the top through that chapter, or `through=cell_id` to stop at a particular cell. To inspect a run without saving outputs or execution metadata, pass `save_outputs=False`. Cells marked `#| eval: false` are skipped. [Execution](05_work.ipynb#executing-notebooks-with-saved-outputs) describes these choices.

## Review evidence before exporting

`notebook_state` compares source hashes with recorded executions and identifies likely stale downstream cells. `review_nb` combines structural, state, narrative, architecture, and style diagnostics:

```python
state = notebook_state(created.path)
report = review_nb(created.path)
report
```

A successful execution and a clean review answer different questions. Execution exercises the selected code. Review also checks notebook structure and the explanation around it. [State and diffs](01_state.ipynb) explains execution evidence; [Structural and style review](04_review.ipynb) explains diagnostics.

For a library notebook with `#| default_exp` and exported definitions, regenerate the Python package with `ship-export`. Review the notebook source diff with `diff_nb`, then build the documentation using the [Fastship workflow](documentation.md).
