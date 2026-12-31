r"""Create, convert, edit, execute, inspect, and review Jupyter and Fastship notebooks (`import nbskill.skill as nbs`).

Run in `clikernel`, not shell `python -c` or heredocs    /shell quoting corrupts notebook code and misses `clikernel` tools. Import `nbskill.skill` directly before `doc()` (`import nbskill` lacks `.skill`).

Use `nbskill` for notebook semantics, single- and multi-repo graphs, runtime surface, impact analysis, `.venv`-aware execution, and structural/architecture review. Prefer `exhash` (`cell_exhash`, `file_exhash`), `aidialog`, and `remold` for line, cell, and AST edits; `nb_outline`, `nb_surface`, `chapter_context`, `symbol_context`, `impact`, `trace_path`, `search_nb`, and `review_nb` emit verified `lnhash` addresses directly.

### Workflow

- Ownership: `generated_owner(py_path)` before editing `.py` (path or list); edit owning `.ipynb` when returned; migrate: `py_to_nb(py_path, dry_run=True)` (call-graph chapter grouping, `tests/` seeds, `TODO`s) or `py_dir_to_nbs(pkg_dir, dry_run=True)`.
- Orient: start with `nb_orient(path)` (`nb_arch` + brief `nb_map` + `nb_surface` + `review_nb`, one cached pass); standalone: `nb_arch(path)` (layers, hubs, communities, inversions, convention layer hints; multi-repo `list[Path]`, `__init__`/multi-hop re-exports), `nb_surface(path)` (routes, CLI scripts, pyskills, config, env vars, SQL tables, `codeskill` workspace neighbors), `nb_map(path, brief=True, include_private=False)`, `nb_outline(path, include_private=True)` (per-H2 signatures, decorators), `cell_semantics(path)`.
- Inspect: `impact(target, scope)` (transitive blast radius, `ship-test`/`pytest` commands; `list[Path]` scope); `trace_path(src, dst, scope)`; `chapter_context(path, chapter)` (one or list; prepends notebook `available_imports`, `prior_helpers`, `test_fixtures`); `symbol_context(target, scope, workspace=False)` (one or list, `list[Path]` scope; `workspace=True` adds `codeskill.workspace_impact` dependents); `search_nb(pattern, path, ..., use_regex=True)` (`rgapi.nbrg` when installed; `use_regex=False` literal).
- Create and edit: `create_nb` and `edit_nb` for atomic cell/metadata ops (targeted ops take `cell_id`); line edits: `exhash` with emitted `lnhash`.
- Tidy: `tidy_nb(path, dry_run=True)` / `tidy_nbs(path)` split overloaded exported cells, headings, mixed imports, optional `@patch` classes (`extract_patch=True`) with AST equivalence checks; `narrative_plan(path)` lists `long-implementation-run` cuts, `after-prose`/`#| hide` quick wins, `tests/` seeds, `@patch` candidates, duplicate helpers, and split suggestions; `narrative_skip_list(root)` emits `nb-narrative-skip` paths.
- Execute and verify: `verify_nb(path, export=False, since="HEAD", include_types=False, only_dirty=True, flags=None)`: optional `ship-export` + dirty `exec_nbs` + `review_nb` (`.ok`, `.summary()`); direct: `exec_nb` / `exec_nbs(..., only_dirty=True, flags=None)` walk ancestors to nearest `.venv` (works in `.worktrees/`), skip Fastship `tst_flags` (`flags=` force-runs), honor `eval`/`skip-execution`, save outputs + `executed_hash`, optional `trace_on_error=True` (`tracefunc`). `ExecResult`: `ok`, `executed_ids`, `skipped_ids`, `outputs` (`CellOutput`), `failure`, `saved`.
- Review and ship: `review_nb(path, since="HEAD", include_types=False, include_api_diff=False, api_base="main", strict=False)` (file, dir, or `list[Path]`) runs one cached pass over structure, state (`tst_flags`, star-import-aware `undefined-name`), target-`.venv`-aware `undeclared-dependency`, output hygiene (local paths, >20 KB, secrets), narrative, architecture (`[tool.nbskill]`, `duplicate-helper`), deduplicated `chkstyle` (`stale-ignore`, `stale-narrative-skip`), diff-scoped readability (`deep-nesting`, `too-many-params`, `missing-doc` when `since=` set), and optional `codeskill` types/API diff; `.ok`/`.summary()` (`since=` skips unchanged notebooks and moves unchanged-cell findings in edited notebooks to `.suppressed`), `strict=True` raises on findings. Diff via `diff_nb(path)` (file, dir, or list) and check freshness via `notebook_state(path)`.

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
ori = nb_orient(nbs_dir)
out = nb_outline(nbs_dir / "00_core.ipynb") if (nbs_dir / "00_core.ipynb").is_file() else None
assert ori.map.notebooks and ori.arch.counts["library"]
if owner is not None: test_eq(owner.name, "00_core.ipynb")
if out is not None: assert out.items
ori.arch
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
    ver = verify_nb(p, since=None)
    test_eq((res_edit.changed, ver.ok, len(ver.execution.results), ver.execution.results[0].outputs[-1].text), (True, True, 1, "42"))
    assert "nbskill.skill" in list_pyskills() and create_nb and exec_nb and nb_surface
ver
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
