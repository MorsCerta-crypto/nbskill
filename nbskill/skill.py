r"""Create, convert, edit, execute, inspect, and review Jupyter and Fastship notebooks (`from nbskill.skill import *`).

`exec_nb` and `exec_nbs` honor Fastship participation (`eval: false`, `skip-execution`, notebook `eval`), persist outputs and `executed_hash` (`save_outputs=True`), and return stdout, values, and tracebacks. `edit_nb` applies atomic hash-checked edits preserving Fastship metadata.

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
|Map notebooks, H2 chapters, role counts, symbols, hidden %|`nb_map(path=".")`|
|Transitive blast radius and minimal test commands|`impact(target, scope=".")`|
|Shortest dependency or call chain|`trace_path(src, dst, scope=".")`|
|Derive cell roles and local symbol relations|`cell_semantics(path)`|
|Read H2 chapter with roles, relations, IDs, hashes, state, outputs|`chapter_context(path, chapter, include_outputs=True)`|
|Symbol `.descriptions`, definition, `.methods`, `.examples`, `.tests`, callers|`symbol_context(target, scope=".")`|
|Regex search with role, class, symbol, and relation filters|`search_nb(pattern, path=".", role=..., class_name=..., symbol=..., relation=...)`|
|Structure, state, semantic narrative, arch, `chkstyle` (`strict=True` raises)|`review_nb(path=".", strict=False)`|
|Cell-level diff with semantic metadata, without JSON or output noise|`diff_nb(path, ref_a="HEAD")`|
|Execution state per cell (clean, dirty, stale, error, unknown)|`notebook_state(path)`|

Raw graph export (`.to_mermaid()`, `.to_json()`): `from nbskill.graph import nb_graph`. In-memory Python-to-cells conversion: `from nbskill.work import py_to_cells`.

## Workflow

- Ownership: `generated_owner(py_path)` before editing `.py`; edit owning `.ipynb` when returned; preview migration: `py_to_nb(py_path, dry_run=True)`.
- Semantics: `cell_semantics()` derives roles (`heading`, `section_description`, `cell_description`, `export`, `doc_export`, `example`, `test`, `imports`, `setup`, `configuration`) and local relations (`defines`, `belongs_to`, `describes`, `demonstrates`, `tests`, `depends_on`, `inferred`); `nb_map()`, `chapter_context()`, `symbol_context()` (`.descriptions`, `.methods`, `.examples`, `.tests`), `search_nb()`, and `review_nb()` build on it.
- Edit: `edit_nb` ops: `replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`, `split_cell` (`at_line` or `at_symbol`, keeps export and cell metadata), `merge_cells` (keeps matching metadata, strips duplicate directives), `set_meta` (cell or notebook metadata; `None` deletes keys).
- Execute: `exec_nb(path)` (`chapter=` or `through=`); `exec_nbs("ship", only_dirty=True)` reruns only dirty or stale notebooks.
- Review and ship: `review_nb(path, strict=True)` (flags missing descriptions, examples, tests, and rejected cross-module exports) and `diff_nb(path)` (shows semantic metadata changes), then `ship-export` and `ship-test`.

## Fastship notebook style

- Structure: one topic per notebook, one concept per H2 (`##`) chapter, `# Title` and `> Subtitle` at top, each heading in its own Markdown cell.
- Prose: contracts, tradeoffs, edge cases; no line-by-line narration.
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
