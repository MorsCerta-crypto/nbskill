r"""Create, convert, edit, execute, inspect, and review Jupyter and Fastship notebooks (`import nbskill.skill as nbs`).

Run in `clikernel`, not shell `python -c` or heredocs    /shell quoting corrupts notebook code and misses `clikernel` tools. Import `nbskill.skill` directly before `doc()` (`import nbskill` lacks `.skill`).

Use `nbskill` for notebook semantics, single- and multi-repo graphs, impact analysis, project-`.venv` execution, and structural/architecture review. Prefer `exhash` (`cell_exhash`, `file_exhash`), `aidialog`, and `remold` for fine-grained line, cell, and AST edits; `chapter_context`, `symbol_context`, `search_nb`, and `review_nb` emit verified `lnhash` addresses directly.

### Workflow

- Ownership: `generated_owner(py_path)` before editing `.py`; edit owning `.ipynb` when returned; migrate with `py_to_nb(py_path, dry_run=True)` or `py_dir_to_nbs(pkg_dir, dry_run=True)`.
- Orient: `nb_arch(path)` (hubs, layers, communities, inversions; accepts `list[Path]` for multi-repo graphs), `nb_map(path, brief=True)` (one line per notebook; omit `brief` for chapter detail), `cell_semantics(path)`.
- Inspect: `impact(target, scope)` (transitive blast radius + `ship-test` and `pytest` commands; accepts `list[Path]`), `trace_path(src, dst, scope)`, `chapter_context(path, chapter)`, `symbol_context(target, scope)`, `search_nb(pattern, path, ..., use_regex=True)` (`rgapi.nbrg` when installed; `use_regex=False` literal).
- Create and edit: `create_nb` and `edit_nb` for atomic cell/metadata ops (targeted ops take `cell_id`); prefer `exhash` for line-level edits using emitted `lnhash` addresses.
- Tidy: `tidy_nb(path, dry_run=True)` and `tidy_nbs(path)` split overloaded exported cells, headings, mixed imports, and optional `@patch` classes (`extract_patch=True`) with AST equivalence checks; `narrative_plan(path)` lists `long-implementation-run` cuts, `after-prose`/`#| hide` quick wins, and `tests/` seeds; `narrative_skip_list(root)` emits `nb-narrative-skip` paths.
- Execute: `exec_nb` and `exec_nbs(..., only_dirty=True)` resolve the nearest project `.venv` (in-process `CaptureShell` when matching `sys.executable`, isolated subprocess otherwise), honor Fastship `eval`/`skip-execution`, save outputs and `executed_hash`, and optionally attach a `tracefunc` line trace (`trace_on_error=True`). `ExecResult`: `ok`, `executed_ids`, `skipped_ids`, `outputs` (`CellOutput`), `failure`, `saved`.
- Review and ship: `review_nb(path, since="HEAD")` checks structure, state, narrative, architecture (single-notebook, project-wide, `[tool.nbskill]` `ignore`/`skip_paths`/`layers`/`forbidden_imports`), and deduplicated `chkstyle`; read `.ok` and `.summary()` (`since=` moves unchanged legacy findings to `.suppressed`); `strict=True` raises `RuntimeError` on any finding (CI/assertions only). Check `diff_nb` and `notebook_state`, then `ship-export` and `ship-test`.

Raw graph export (`.to_mermaid()`, `.to_json()`): `from nbskill.graph import nb_graph`. In-memory Python-to-cells conversion: `from nbskill.work import py_to_cells`.

### Fastship notebook style

- Structure: one topic per notebook, one concept per H2 (`##`) chapter, `# Title` and `> Subtitle` at top, each heading in its own Markdown cell.
- Prose: contracts, tradeoffs, edge cases; no line-by-line narration.
- Lessons: definition, explanation, visible example, and focused assertion in one H2 chapter; share one lesson across related helpers.
- Idioms: `@patch` methods beside prose; end examples with a bare value (not `print(x)`); test errors with `expect_fail` or `test_fail` (not `try`/`except`).
- State: dedicated import cells; never rely on `#| eval: false` bindings or reassign shared names; `#| hide` only for distracting setup, never logic or style suppression.

```python
nbs_dir = Path("ship") if Path("ship").is_dir() else Path(".")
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
    res_run, res_rev = exec_nbs(tmp, only_dirty=True), review_nb(p)
    test_eq((res_edit.changed, res_run.ok, len(res_run.results), res_run.results[0].outputs[-1].text, res_rev.ok), (True, True, 1, "42", True))
    assert "nbskill.skill" in list_pyskills() and create_nb and exec_nb
res_run
```"""

__all__ = ['create_nb', 'py_to_nb', 'py_dir_to_nbs', 'edit_nb', 'exec_nb', 'exec_nbs', 'nb_orient', 'verify_nb',
           'nb_arch', 'impact', 'trace_path', 'nb_map', 'nb_outline', 'nb_surface', 'generated_owner',
           'chapter_context', 'symbol_context', 'search_nb', 'review_nb', 'diff_nb', 'notebook_state',
           'cell_semantics', 'tidy_nb', 'tidy_nbs', 'narrative_plan', 'narrative_skip_list']

from .context import cell_semantics, chapter_context, nb_map, nb_outline, nb_surface, search_nb, symbol_context
from .core import generated_owner
from .graph import impact, nb_arch, trace_path
from .review import review_nb
from .state import diff_nb, notebook_state
from .tidy import narrative_plan, narrative_skip_list, tidy_nb, tidy_nbs
from .work import create_nb, edit_nb, exec_nb, exec_nbs, nb_orient, py_dir_to_nbs, py_to_nb, verify_nb
