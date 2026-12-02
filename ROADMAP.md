# nbskill roadmap

`nbskill` is a central Python package and Pyskill for AI coding agents working with Jupyter and Fastship notebooks, built around three pillars:

1. **Central notebook creation, editing, and execution:** `py_to_nb`, `py_to_cells`, `create_nb`, atomic `edit_nb` with strict hash/match checks, and `exec_nb` saving outputs by default and returning rendered cell outputs directly to the caller.
2. **Structural architecture & focused context:** `nb_graph`, `nb_arch`, `impact`, `trace_path`, `nb_map`, `generated_owner`, `chapter_context` (with saved outputs by default), `symbol_context`, and `search_nb`.
3. **Honest structural, architectural, and narrative review:** `review_nb` / `check_nb` combining `chkstyle` with cell-order, `#| eval: false`, resolved internal star imports, shared-state, heading-hygiene, hide-balance, chapter-local lesson, and project-wide architecture checks, paired with `diff_nb` and `notebook_state`.

## Guardrails

- Keep notebook creation, editing, execution, and Python-to-notebook conversion deterministic, fast, and free of hidden side effects.
- Every notebook in `ship/` must pass `ship-test`, `chkstyle`, and `review_nb` without `#| hide` workarounds.
- Keep generated Python in `nbskill/` strictly derived from `ship/` via `ship-export`.
