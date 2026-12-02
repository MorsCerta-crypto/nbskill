---
title: Build and preview the documentation
description: Build searchable HTML, Markdown, and agent documentation with Fastship.
order: -1
---

nbskill uses [Fastship](https://ship.fast.ai/) to export, test, and document the notebooks in `nbs/`. Fastship combines the notebook workflow with the documentation renderer developed in Octavo. The site includes Pagefind search, symbol links, chapter navigation, Markdown copies, and documentation indexes for agents.

## Build locally

From the repository root:

```sh
uv sync --locked
uv run --locked ship-export
uv run --locked ship-test
uv run --locked ship-docs --strict
```

`ship-export` regenerates the Python package, symbol index, and README from notebook sources. `ship-test` runs notebook lessons and the Python test suite once. `ship-docs --strict` builds the site and reports broken local links as errors.

The site is written to `_docs/`. Each source page has an HTML version and a Markdown copy. Fastship also generates the Pagefind index, sitemap, `llms.txt`, and companion documentation indexes. Treat `_docs/` as generated output.

## Preview changes

```sh
uv run --locked ship-preview
```

Open the local address printed by the command. Fastship rebuilds the site when source files change. Refresh the browser after a rebuild. The renderer runs in Python and requires no Quarto installation.

## Keep notebook output current

Fastship renders saved notebook outputs. A documentation build does not execute ordinary notebook lessons. It processes imports and API documentation while rendering.

After changing a lesson, run `exec_nb` and inspect the returned outputs and failure details. Before sharing changes, refresh saved outputs and rebuild:

```sh
uv run --locked ship-export
uv run --locked ship-test --save
uv run --locked ship-docs --strict
```

`exec_nb` also records execution hashes used by `notebook_state`. `ship-test --save` refreshes outputs without adding those hashes. A successful test run and a clean state report describe different evidence. See [Getting started](getting_started.md) for the read, edit, execute, and review sequence.

The plain `python` fences in these Markdown guides are illustrative. Executable notebook lessons provide the behavior checks.

## Link source pages and symbols

Use source filenames in authored links, such as `[Execution](05_work.ipynb)`. Fastship resolves them for HTML and Markdown. The execution page becomes `work.html`, with `work.md` as its Markdown copy.

Backticked public symbols such as `edit_nb`, `exec_nb`, and `review_nb` link to their API documentation. The package registers its symbol index through the `fastship` entry point so compatible projects can link to nbskill symbols.

Fastship supports callouts, tabs, cross references, diagrams, and directory sections. Use these when they clarify a notebook lesson. See the [Fastship documentation guide](https://ship.fast.ai/explanations/docs.md) for supported syntax.

## Configure the site

Packaging metadata and site settings live in `pyproject.toml`. `[tool.fastship]` sets `ship-path = "nbs"`, navigation links, table of contents depth, and notebook metadata to retain when cleaning. Fastship reads the title, description, repository, and documentation address from the package metadata.

The site uses Fastship's native theme and search. Notebook filenames and public page addresses remain stable. New notebooks can stay in `nbs/` alongside the existing sources.

Building the site does not deploy it. Serve `_docs/` with static hosting when publishing the documentation.
