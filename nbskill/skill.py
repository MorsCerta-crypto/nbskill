r"""Use `nbskill.skill` as the central tool for creating, converting, editing, executing, understanding, and reviewing Jupyter/nbdev notebooks (`from nbskill.skill import *`).

`exec_nb` saves cell outputs and execution hashes back to the notebook by default (`save_outputs=True`) and returns every cell's rendered output directly in `ExecResult` so you immediately see stdout, return values, and tracebacks. `py_to_nb`, `py_to_cells`, and `create_nb` turn Python modules or structured cell specs into clean, chaptered nbdev notebooks ready for `edit_nb`, `exec_nb`, and `review_nb`.

## Choose a function

| Question / task | Call |
|---|---|
| Convert a `.py` file into a structured nbdev notebook | `py_to_nb(py_path, nb_path=None, dry_run=False)` |
| Convert Python source text into structured `NbCell`s | `py_to_cells(source, default_exp=None)` |
| Create a notebook from `%%markdown`/`%%code` spec or cells | `create_nb(path, content=None, default_exp=..., title=..., subtitle=...)` |
| Apply atomic cell edits with strict hash and match checks | `edit_nb(path, ops, dry_run=False)` |
| Run notebook (or through chapter/cell ID), save and show outputs | `exec_nb(path, chapter=..., through=..., save_outputs=True)` |
| Route a `.py` file back to its source notebook | `generated_owner(py_path)` |
| Architecture overview (hubs, layers, communities, inversions) | `nb_arch(path=".")` |
| Map notebooks, H2 chapters, symbols, hidden % | `nb_map(path=".")` |
| Full hybrid graph (`.to_mermaid()`, `.to_json()`, `@patch` index) | `nb_graph(path=".")` |
| Transitive blast radius and minimal test commands | `impact(target, scope=".")` |
| Shortest dependency or call chain between modules/symbols | `trace_path(src, dst, scope=".")` |
| Read one H2 chapter with IDs, hashes, freshness, and outputs | `chapter_context(path, chapter, include_outputs=True)` |
| Symbol prose, definition, `@patch` API, callees, resolved callers | `symbol_context(target, scope=".")` |
| Smart-case regex search across notebook cells | `search_nb(pattern, path=".")` |
| Structure, state, narrative, architecture, and style checks | `review_nb(path=".")` / `check_nb(path=".")` |
| Cell-level diff (code + Markdown, no JSON/output noise) | `diff_nb(path, ref_a="HEAD")` |
| Clean/dirty/stale execution state per cell | `notebook_state(path)` |

## Core notebook workflow

1. **Check ownership first:** Call `generated_owner(py_path)` before editing any `.py` file; if it returns a `.ipynb`, edit the notebook instead. To turn a handwritten `.py` module into a notebook, run `py_to_nb(py_path)` (use `dry_run=True` to preview chapters and exports first).
2. **Orient before editing:** Use `nb_arch()` or `nb_map()` to locate chapters, `impact()` + `trace_path()` for blast radius, and `chapter_context()` or `symbol_context()` to get cell IDs, source hashes, and saved outputs.
3. **Create and edit atomically:** Use `create_nb` for new notebooks and `edit_nb` for `replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, and `move_cell` with strict match and `expected_hash` checks.
4. **Execute and inspect outputs:** Run `exec_nb(path)` (or `chapter=...` / `through=...`) after edits. Outputs and `executed_hash` are saved to the notebook by default and returned on `ExecResult.outputs` so you can verify actual results directly.
5. **Review and export:** Run `review_nb(path)` and `diff_nb(path)` before exporting with `nbdev-export` and running `nbdev-test`.

## Writing readable nbdev notebooks

- Structure: one topic per notebook; one concept per H2 (`##`) chapter; H1 title + `>` subtitle at top; each heading in its own Markdown cell so Jupyter collapses sections cleanly.
- Prose: lean, direct sentences explaining contracts, tradeoffs, and edge cases; never narrate code line by line.
- Lessons: keep definition, explanation, visible example, and focused assertion inside the same H2 chapter; group related helpers under one shared chapter lesson instead of writing filler tests per trivial helper.
- Idioms: develop class methods beside their explanation with `@patch`; end visible examples with a bare value (not `print(x)`); verify errors with `expect_fail` or `test_fail` (not `try`/`except`).
- State: dedicated cells for imports (exported vs lesson); never depend on `#| eval: false` bindings or silently reassign shared names read earlier.
- Visibility: keep implementation visible and explained; `#| hide` is for genuine distracting setup only, never to conceal logic or silence style checks.

```python
nbs_dir = Path("nbs") if Path("nbs").is_dir() else Path(".")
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
tr = trace_path("06_skill", "00_core", scope=nbs_dir)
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
    res_run, res_rev = exec_nb(p), review_nb(p)
    test_eq((res_edit.changed, res_run.ok, res_run.saved, res_run.outputs[-1].text, res_rev.ok), (True, True, True, "42", True))
    assert "nbskill.skill" in list_pyskills() and create_nb and py_to_cells
res_run
```

Docs: https://MorsCerta-crypto.github.io/nbskill/skill.html.md"""

# AUTOGENERATED! DO NOT EDIT! File to edit: ../nbs/06_skill.ipynb.

# %% auto #0
__all__ = ['create_nb', 'py_to_nb', 'py_to_cells', 'edit_nb', 'exec_nb', 'nb_graph', 'nb_arch', 'impact', 'trace_path', 'nb_map',
           'generated_owner', 'chapter_context', 'symbol_context', 'search_nb', 'review_nb', 'check_nb', 'diff_nb',
           'notebook_state']

# %% ../nbs/06_skill.ipynb #92f21a97
from .context import chapter_context, nb_map, search_nb, symbol_context
from .core import generated_owner
from .graph import impact, nb_arch, nb_graph, trace_path
from .review import check_nb, review_nb
from .state import diff_nb, notebook_state
from .work import create_nb, edit_nb, exec_nb, py_to_cells, py_to_nb

# %% ../nbs/06_skill.ipynb #1f7c2bb3
_all_ = [create_nb, py_to_nb, py_to_cells, edit_nb, exec_nb, nb_graph, nb_arch, impact, trace_path,
    nb_map, generated_owner, chapter_context, symbol_context, search_nb, review_nb, check_nb, diff_nb, notebook_state]
