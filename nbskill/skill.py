r"""Create, convert, edit, execute, inspect, and review Jupyter and Fastship notebooks (`from nbskill.skill import *`).

`exec_nb` and `exec_nbs` save outputs and `executed_hash` by default (`save_outputs=True`) and return rendered stdout, values, and tracebacks. `create_nb` and `py_to_nb` build chaptered Fastship notebooks; `edit_nb` applies atomic hash-checked edits (`replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`, `split_cell`, `merge_cells`, `set_meta`).

## Functions

|Task|Call|
|-|-|
|Convert `.py` to Fastship notebook|`py_to_nb(py_path, nb_path=None, dry_run=False)`|
|Create notebook from spec, cells, or scaffold|`create_nb(path, content=None, default_exp=..., title=..., subtitle=...)`|
|Atomic cell and metadata edits|`edit_nb(path, ops, dry_run=False)`|
|Run one notebook, save and return outputs|`exec_nb(path, chapter=..., through=..., save_outputs=True)`|
|Run directory or list (`only_dirty=True` skips clean)|`exec_nbs(path=".", only_dirty=False, save_outputs=True)`|
|Route generated `.py` to owning `.ipynb`|`generated_owner(py_path)`|
|Architecture overview (hubs, layers, communities, inversions)|`nb_arch(path=".")`|
|Map notebooks, H2 chapters, symbols, hidden %|`nb_map(path=".")`|
|Transitive blast radius and minimal test commands|`impact(target, scope=".")`|
|Shortest dependency or call chain|`trace_path(src, dst, scope=".")`|
|Read one H2 chapter with IDs, hashes, freshness, outputs|`chapter_context(path, chapter, include_outputs=True)`|
|Symbol prose, definition, `@patch` or class methods, callees, callers|`symbol_context(target, scope=".")`|
|Smart-case regex search across notebook cells|`search_nb(pattern, path=".")`|
|Structure, state, narrative, architecture, `chkstyle` (`strict=True` raises)|`review_nb(path=".", strict=False)`|
|Cell-level diff without JSON or output noise|`diff_nb(path, ref_a="HEAD")`|
|Execution state per cell (clean, dirty, stale, error, unknown)|`notebook_state(path)`|

Raw graph export (`.to_mermaid()`, `.to_json()`): `from nbskill.graph import nb_graph`. In-memory Python-to-cells conversion: `from nbskill.work import py_to_cells`.

## Workflow

- Ownership: call `generated_owner(py_path)` before editing `.py`; edit the owning `.ipynb` when returned. Preview `.py` migration with `py_to_nb(py_path, dry_run=True)`.
- Orient: `nb_arch()` or `nb_map()` for layout; `impact()` and `trace_path()` for blast radius; `chapter_context()` or `symbol_context()` for cell IDs, hashes, and saved outputs.
- Edit: `edit_nb` ops: `replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`, `split_cell` (`at_line` or `at_symbol`, preserves `#| export`), `merge_cells`, `set_meta` (cell or notebook metadata; `None` deletes keys).
- Execute: `exec_nb(path)` for one notebook (`chapter=` or `through=` scopes runs); `exec_nbs("ship", only_dirty=True)` after multi-notebook edits to rerun only dirty or stale notebooks.
- Review and ship: `review_nb(path, strict=True)` and `diff_nb(path)`, then `ship-export` and `ship-test`.

## Fastship notebook style

- Structure: one topic per notebook, one concept per H2 (`##`) chapter, `# Title` and `> Subtitle` at top, each heading in its own Markdown cell.
- Prose: contracts, tradeoffs, edge cases; never narrate code line by line.
- Lessons: definition, explanation, visible example, and focused assertion in one H2 chapter; share one lesson across related helpers.
- Idioms: `@patch` methods beside prose; end examples with a bare value (not `print(x)`); test errors with `expect_fail` or `test_fail` (not `try`/`except`).
- State: dedicated import cells; never rely on `#| eval: false` bindings or reassign shared names; `#| hide` only for distracting setup, never logic or style suppression.

```python
nbs_dir = next((Path(d) for d in ("ship", "nbs") if Path(d).is_dir()), Path("."))
owner = generated_owner(Path("nbskill/core.py")) if Path("nbskill/core.py").is_file() else None
arch = nb_arch(nbs_dir)
proj = nb_map(nbs_dir)
assert proj.notebooks and arch.counts["library"]
if owner is not None: test_eq(owner.name, "00_core.ipynb")
arch
```

```python
ctx = symbol_context("generated_owner", scope=nbs_dir)
imp = impact("generated_owner", scope=nbs_dir)
tr = trace_path("05_work", "00_core", scope=nbs_dir)
test_eq((ctx.chapter, tr.found), ("Project notebooks and source ownership", True))
assert ctx.definitions and ctx.examples and imp.notebooks
imp
```

```python
with TemporaryDirectory() as tmp:
    py_p = Path(tmp) / "lesson.py"
    py_p.write_text('"Small example."\n\ndef double(x):\n    "Multiply a number by two."\n    return x * 2\n')
    created = py_to_nb(py_p)
    p = Path(created.path)
    res_edit = edit_nb(p, [dict(op="insert_cell", after=created.cell_ids[-1], source="ans = double(21)\nassert ans == 42\nans")])
    res_run, res_rev = exec_nbs(tmp, only_dirty=True), review_nb(p, strict=True)
    test_eq((res_edit.changed, res_run.ok, len(res_run.results), res_run.results[0].outputs[-1].text, res_rev.ok), (True, True, 1, "42", True))
    assert "nbskill.skill" in list_pyskills() and create_nb and exec_nb
res_run
```"""

__all__ = ['create_nb', 'py_to_nb', 'edit_nb', 'exec_nb', 'exec_nbs', 'nb_arch', 'impact', 'trace_path', 'nb_map',
           'generated_owner', 'chapter_context', 'symbol_context', 'search_nb', 'review_nb', 'diff_nb',
           'notebook_state', 'cell_semantics']

from .context import cell_semantics, chapter_context, nb_map, search_nb, symbol_context
from .core import generated_owner
from .graph import impact, nb_arch, trace_path
from .review import review_nb
from .state import diff_nb, notebook_state
from .work import create_nb, edit_nb, exec_nb, exec_nbs, py_to_nb
