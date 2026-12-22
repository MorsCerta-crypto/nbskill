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

- Route or convert `.py`: `nbs.generated_owner(py_path)` before editing `.py`; edit owning `.ipynb` when returned; preview migration: `nbs.py_to_nb(py_path, dry_run=True)`.
- Orient: `nbs.nb_arch()` (layers, hubs, communities, inversions); `nbs.nb_map()` (chapters, role counts, symbols); `nbs.cell_semantics(path)` (roles and local symbol relations).
- Inspect: `nbs.impact(target)` (blast radius, test commands); `nbs.trace_path(src, dst)` (dependency or call chains); `nbs.chapter_context(path, chapter)` (roles, relations, IDs, hashes, outputs); `nbs.symbol_context(target)` (`.descriptions`, definitions, `.methods`, `.examples`, `.tests`, callers); `nbs.search_nb(pat, role=..., class_name=..., symbol=..., relation=..., use_regex=True)`.
- Create and edit: `nbs.create_nb(path, content, ...)` and `nbs.edit_nb(path, ops)` (`replace_text`, `replace_cell`, `insert_cell`, `delete_cell`, `move_cell`, `split_cell`, `merge_cells`, `set_meta`; targeted ops take `cell_id`, optional `expected_hash`, `dry_run=True`), preserving Fastship metadata. Line-level edits: `exhash` (`cell_exhash`, `file_exhash`).
- Tidy: `nbs.tidy_nb(path, dry_run=True)` / `nbs.tidy_nbs(path)` split overloaded exported cells, headings, mixed imports, and optional `@patch` classes (`extract_patch=True`) with AST equivalence checks; `nbs.narrative_plan(path)` lists `long-implementation-run` cuts, `after-prose`/`#| hide` quick wins, and `tests/` seeds; `nbs.narrative_skip_list(root)` emits `nb-narrative-skip` paths.
- Execute: `nbs.exec_nb(path, chapter=..., through=...)` or `nbs.exec_nbs(dir_or_list, only_dirty=True)`; honors `eval: false`, `skip-execution`, and notebook `eval`; `save_outputs=True` persists outputs and `executed_hash` and returns an `ExecResult` (`ok`, `executed_ids`, `skipped_ids`, `outputs`, `failure`, `saved`; each output is `CellOutput` with `cell_id`, `cell_idx`, `chapter`, `text`, `is_error`).
- Review and ship: `nbs.review_nb(path, since="HEAD")` (structure, state, narrative, arch, `chkstyle`; read `.ok`/`.summary()`, `strict=True` raises on any finding for CI gates) and `nbs.diff_nb(path)` (includes semantic metadata) before `ship-export` and `ship-test`.

## Fastship notebook style

- One topic per notebook, one concept per H2 (`##`) chapter, `# Title` and `> Subtitle` at top, each heading in its own Markdown cell.
- Contracts, tradeoffs, and edge cases; no line-by-line narration.
- Definition, visible example, and focused assertion in one chapter; share one lesson across related helpers.
- `@patch` methods beside prose; end examples with bare values (not `print(x)`); test errors with `expect_fail` or `test_fail` (not `try`/`except`).
- `#| hide` only for distracting setup, never logic or style suppression.
