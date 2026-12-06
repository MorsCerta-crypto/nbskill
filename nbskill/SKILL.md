---
name: jupyter-notebooks
description: Create, convert, edit, execute, inspect, and review Jupyter and Fastship notebooks using `nbskill.skill`.
---

# nbskill

Load `nbskill.skill` in Python and read its docs before calling functions:

```python
from pyskills import doc
import nbskill.skill as nbs
doc(nbs)
```

## Core loop

- Route or convert `.py`: call `nbs.generated_owner(py_path)` before editing any `.py`; edit the owning `.ipynb` when returned. Preview `.py` migration with `nbs.py_to_nb(py_path, dry_run=True)`.
- Orient: `nbs.nb_arch()` for layers, hubs, communities, inversions; `nbs.nb_map()` for chapters and symbols.
- Inspect: `nbs.impact(target)` for blast radius and minimal test commands; `nbs.trace_path(src, dst)` for call or dependency chains; `nbs.chapter_context(path, chapter)` or `nbs.symbol_context(target)` for prose, definitions, methods, callers, IDs, hashes, and outputs.
- Create and edit: `nbs.create_nb(path, content, ...)` and `nbs.edit_nb(path, ops)` (`replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`, `split_cell`, `merge_cells`, `set_meta`) with `expected_hash` and `dry_run=True`.
- Execute: `nbs.exec_nb(path, chapter=..., through=...)` for one notebook or `nbs.exec_nbs(dir_or_list, only_dirty=True)` for dirty or stale notebooks; `save_outputs=True` persists outputs and `executed_hash` and returns stdout, values, and tracebacks directly.
- Review and ship: `nbs.review_nb(path, strict=True)` and `nbs.diff_nb(path)` before `ship-export` and `ship-test`.

## Fastship notebook style

- One topic per notebook, one concept per H2 (`##`) chapter, `# Title` and `> Subtitle` at top, each heading in its own Markdown cell.
- State contracts, tradeoffs, and edge cases; never narrate code line by line.
- Keep definition, visible example, and focused assertion in one chapter; share one lesson across related helpers.
- Develop methods with `@patch` beside prose; end examples with bare values (not `print(x)`); test errors with `expect_fail` or `test_fail` (not `try`/`except`).
- Reserve `#| hide` for distracting setup, never logic or style suppression.
