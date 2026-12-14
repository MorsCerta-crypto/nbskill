# Changelog

## 0.0.28

- **Fastship compatibility and execution**: delegate directive parsing and execution participation (`eval: false`, `skip-execution`, notebook-level `eval` and `default_exp`) to `fastcore.nbio`, reject falsy export metadata, flag cross-module `#| export <mod>` overrides in `review_nb`, preserve semantic metadata across `split_cell`/`merge_cells`, and include non-volatile metadata in `diff_nb`.
- **Semantic cell roles and relationships**: add `cell_semantics` deriving overlapping roles (`heading`, `section_description`, `cell_description`, `export`, `doc_export`, `example`, `test`, `imports`, `setup`, `configuration`) and local relationships (`defines`, `belongs_to`, `describes`, `demonstrates`, `tests`, `depends_on`, `inferred`).
- **Tool integration**: show roles and relations in `chapter_context` and `nb_map`, separate `.descriptions`, `.methods`, `.examples`, and `.tests` in `symbol_context`, add `role`, `class_name`, `symbol`, and `relation` filters in `search_nb`, and drive narrative checks in `review_nb` from `cell_semantics`.
- **Exact cell ID matching**: prefer an exact cell ID match before matching unique prefixes across edit and execution helpers.

