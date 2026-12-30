---
name: jupyter-notebooks
description: Create, convert, edit, execute, inspect, and review Jupyter and Fastship notebooks using `nbskill.skill`.
---

# nbskill

Run `nbskill` in `clikernel`, not shell `python -c` or heredocs    /shell quoting corrupts notebook code and misses `clikernel` tools. Import `nbskill.skill` directly before `doc()` (`import nbskill` lacks `.skill`; bare `doc(nbskill.skill)` raises `NameError`):

```python
import nbskill.skill as nbs
doc(nbs)
```

## Core loop

- Ownership: `nbs.generated_owner(py_path)` before editing `.py` (path or list); edit owning `.ipynb` when returned; migrate: `nbs.py_to_nb(py_path, dry_run=True)` (call-graph grouping, `tests/` seeds, `TODO`s).
- Orient: start with `nbs.nb_orient(path)` (`nb_arch` + brief `nb_map` + `nb_surface` + `review_nb`, one cached pass); standalone: `nbs.nb_arch()` (layers, hubs, communities, inversions, convention layer hints; multi-repo `list[Path]`), `nbs.nb_surface(path)` (routes, CLI scripts, pyskills, config, env vars, SQL tables, workspace neighbors), `nbs.nb_map(path, brief=True, include_private=False)`, `nbs.nb_outline(path)` (per-H2 signatures, decorators, `lnhash`), `nbs.cell_semantics(path)`.
- Inspect (emits verified `lnhash`): `nbs.impact(target)` (blast radius, test commands); `nbs.trace_path(src, dst)`; `nbs.chapter_context(path, chapter)` (one or list; prepends notebook imports/helpers/fixtures, roles, outputs); `nbs.symbol_context(target, scope=..., workspace=False)` (one or list, `list[Path]` scope; `workspace=True` adds cross-repo dependents); `nbs.search_nb(pat, role=..., class_name=..., symbol=..., relation=..., use_regex=True)`.
- Create and edit: `nbs.create_nb(path, content, ...)` and `nbs.edit_nb(path, ops)` (`replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`, `split_cell`, `merge_cells`, `set_meta`; targeted ops take `cell_id`, optional `expected_hash`, `dry_run=True`), preserving Fastship metadata; line edits: `exhash` (`cell_exhash`, `file_exhash`).
- Tidy: `nbs.tidy_nb(path, dry_run=True)` / `nbs.tidy_nbs(path)` split overloaded exported cells, headings, mixed imports, optional `@patch` classes (`extract_patch=True`) with AST checks; `nbs.narrative_plan(path)` lists cuts, quick wins, `tests/` seeds, `@patch` candidates, duplicate helpers, and split hints; `nbs.narrative_skip_list(root)` emits `nb-narrative-skip` paths.
- Execute and verify: `nbs.verify_nb(path, export=False, since="HEAD", include_types=False, flags=None)`: optional `ship-export` + dirty `exec_nbs` + `review_nb`; direct: `nbs.exec_nb(path, chapter=..., through=..., flags=...)` / `nbs.exec_nbs(dir_or_list, only_dirty=True, flags=...)` (walks ancestors to `.venv` incl. `.worktrees/`, skips Fastship `tst_flags` unless `flags=`, honors `eval`/`skip-execution`, saves outputs + `executed_hash`).
- Review and ship: `nbs.review_nb(path, since="HEAD", include_types=False, include_api_diff=False)` (one cached pass: structure, state with `tst_flags` + star-import `undefined-name`, undeclared deps, output hygiene, narrative, arch + duplicate helpers, deduplicated `chkstyle` + stale ignores, diff-scoped readability when `since=` set; `.ok`/`.summary()`, `strict=True` raises on findings) and `nbs.diff_nb(path)` (file, dir, or list) before `ship-export` and `ship-test`.

## Fastship notebook style

- One topic per notebook, one concept per H2 (`##`) chapter, `# Title` and `> Subtitle` at top, each heading in its own Markdown cell.
- Contracts, tradeoffs, and edge cases; no line-by-line narration.
- Definition, visible example, and focused assertion in one chapter; share one lesson across related helpers.
- `@patch` methods beside prose; end examples with bare values (not `print(x)`); test errors with `expect_fail` or `test_fail` (not `try`/`except`).
- `#| hide` only for distracting setup, never logic or style suppression.
