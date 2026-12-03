# Development and releases

Develop on `pr/<description>` from `main`, run the local checks, and use the workspace tool `ease-pr` to open a pull request, squash-merge it into `main`, and clean the verified branch. Release from clean, verified `main` via Fastship (`ship-release`), which pushes the `v<version>` tag so `package-release.yml` builds and publishes the GitHub release.

See [DEVELOPMENT.md](DEVELOPMENT.md) for setup, tests, and releases and [WORKFLOW.md](WORKFLOW.md) for the shared policy.

<!-- ease-dev:start -->
## Gemeinsamer Entwicklungsablauf

Die zentrale Anleitung für `fastws`, `fastship`, `chkstyle`/`fastfmt` und die GitHub-Actions-Workflows liegt in `ease-ws/DEV.md`, der verbindliche Prozess in `ease-ws/WORKFLOW.md`. Vor Commit und Push lokal `uv run ship-prepare` und `uv run chkstyle` (bei Rust `cargo-fastfmt --check` und `cargo test --locked`) ausführen; Releases erfolgen aus sauberem `main` mit `ship-release`.
<!-- ease-dev:end -->

## Freigabepfad dieses Projekts

Veröffentliche die getestete Bibliothek unter einem numerischen Versionstag `<version>` in GitHub Releases. Die ausgelieferte Version umfasst Notebookquellen und den geprüften Export. Die automatische Veröffentlichung per Tag gehört zum Release-Workflow. GitHub Pages hat einen eigenen Dokumentationsweg.
