---
title: Build and preview the documentation
description: Publish notebook lessons as searchable HTML and Markdown with Octavo.
order: -1
---

nbskill uses [Octavo](https://answerdotai.github.io/octavo/) through nbdev to render the notebooks in `nbs/`. The same source contains the implementation, explanations, examples, and saved outputs. The site adds navigation, symbol links, a table of contents, and Pagefind search.

## Build locally

From the repository root, install the locked development environment and build:

```sh
uv sync --locked
uv run --locked nbdev-docs
```

The site is written to `_docs/`. Each notebook or guide produces an HTML page and a Markdown copy. The build also generates `llms.txt` and companion indexes, a search index, and a sitemap using the configured public site address.

Octavo replaces the output directory on every build. The configured `output: ../_docs` is relative to `nbs/octavo.yml` and keeps generated files separate from the notebook sources.

## Preview changes

```sh
uv run --locked nbdev-preview
```

Preview serves the site locally and rebuilds when source files change. Refresh the browser after a rebuild. No Quarto installation is needed for either command.

## Keep notebook output current

Octavo renders notebook outputs already stored in the source. It does not execute the notebook examples while building the site. nbdev processes the notebook's imports and API documentation as part of rendering.

After changing a lesson, execute the affected notebook with `exec_nb` and inspect its returned outputs and failure details. Then regenerate the package and README when their source changed:

```sh
uv run --locked nbdev-export
uv run --locked nbdev-readme
uv run --locked nbdev-docs
```

Plain Markdown guides contain illustrative code blocks. Those blocks do not execute during a build. Executable notebook lessons remain the evidence for nbskill's behavior. See [Getting started](getting_started.md) for a complete read, edit, execute, and review sequence.

## Link source pages and symbols

Use source filenames in authored links, such as `[Execution](05_work.ipynb)`. Octavo resolves them separately for HTML and Markdown. Each notebook keeps its existing page name, such as `work.html`, while Markdown copies use `work.md`.

Backticked public symbols such as `edit_nb`, `exec_nb`, and `review_nb` link to their API documentation. The package's existing nbdev entry point exposes its symbol index to other compatible documentation sites.

Octavo also supports callouts, tabs, cross references, diagrams, and directory sections. Add them when they help explain a notebook concept. [Octavo's documentation](https://answerdotai.github.io/octavo/) describes the supported syntax.

## Configure the site

`nbs/octavo.yml` selects Octavo for `nbdev-docs` and `nbdev-preview`. It sets the output directory, navigation, public site address, and table of contents depth. The configuration excludes the retained Quarto sidebar, metadata, and stylesheet from published assets.

The site uses Octavo's native theme and search. The old Quarto `cosmo` theme, Bootstrap stylesheet selectors, and issue action menu are not reproduced. The header's GitHub link opens the source repository. Legacy Quarto configuration remains available in the checkout for comparison.

The generated `_docs/` directory can be served by static hosting. Building locally does not deploy it to GitHub Pages.
