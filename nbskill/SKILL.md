---
name: jupyter-notebooks
description: Central tool for creating notebooks (including from Python files), atomic cell editing, output-saving notebook execution, architecture/context search, clean diffs, and Fastship structural/style review.
---

# nbskill

Use `nbskill.skill` as your central edit, execute, conversion, and review tool whenever working with Jupyter or Fastship notebooks and generated `.py` modules. Load it in Python and read its module documentation before calling functions:

```python
from pyskills import doc
import nbskill.skill as nbs
doc(nbs)
```

## Core loop

1. **Route or convert Python files:** Call `nbs.generated_owner(py_path)` before editing any `.py` file; if it returns a `.ipynb`, edit that notebook instead of the generated module. To turn a handwritten `.py` module into a clean Fastship notebook, call `nbs.py_to_nb(py_path)` (pass `dry_run=True` to preview chapters and exports first) or `nbs.py_to_cells(source)`.
2. **Orient fast:** Call `nbs.nb_arch()` for a compact architecture overview (layers, God-Hubs, communities, inversions) or `nbs.nb_map()` for the chapter-level outline.
3. **Understand before editing:** Call `nbs.impact("symbol_or_nb")` for transitive blast radius and minimal test commands, `nbs.trace_path(src, dst)` to trace cross-module flows, and `nbs.chapter_context(path, "chapter")` or `nbs.symbol_context("symbol")` to inspect explanations, definitions, `@patch` methods, callees, resolved callers, cell IDs, source hashes, and saved outputs.
4. **Create and edit atomically:** Create new notebooks with `nbs.create_nb(path, content, default_exp=..., title=..., subtitle=...)` and apply cell edits with `nbs.edit_nb(path, ops)` (`replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`) using `expected_hash` and `dry_run=True` when needed.
5. **Execute and see outputs:** Run `nbs.exec_nb(path)` (or scope with `chapter=...` / `through=...`). By default `save_outputs=True` persists cell outputs and `executed_hash` to the notebook, and `ExecResult.outputs` (plus `str(result)`) shows stdout, stderr, return values, and tracebacks directly.
6. **Review and export:** Run `nbs.review_nb(path)` and `nbs.diff_nb(path)` before exporting with `ship-export` and running `ship-test`. Fix structural, state, narrative, style, and project-wide architectural findings.

## Good Fastship notebook style

- Organize one concept per H2 (`##`) chapter; put every heading in its own Markdown cell; open with `# Title` and `> Subtitle`.
- Keep prose lean: explain *why*, contracts, and edge cases; never narrate code line by line.
- Place a visible example and focused assertion inside the same chapter as the exported code; let related helpers share one clear lesson.
- Use `@patch` to explain class methods beside their code, bare final expressions instead of `print(x)`, and `expect_fail`/`test_fail` instead of manual `try`/`except`.
- Never use `#| hide` to conceal substantial logic or silence style checks.
