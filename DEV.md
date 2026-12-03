# Development and releases

Develop on `pr/<description>` from `main`, run the local checks, and use the workspace tool `ease-pr` to open a pull request, squash-merge it into `main`, and clean the verified branch. Release from clean, verified `main` via Fastship (`ship-release`), which pushes the `v<version>` tag so `package-release.yml` builds and publishes the GitHub release.

See [DEVELOPMENT.md](DEVELOPMENT.md) for setup, tests, and releases and [WORKFLOW.md](WORKFLOW.md) for the shared policy.

<!-- ease-dev:start -->
## Gemeinsamer Entwicklungsablauf

Neue Arbeit beginnt auf einem `pr/<beschreibung>`-Branch vom aktuellen `main`. Die vollständige Entwicklungsanleitung für `fastws`, `fastship`, `chkstyle`/`fastfmt`, zentrale Workflows (`MorsCerta-crypto/ease-workflows`) und GCP-Diagnose (`solvegcp`) liegt zentral in `ease-ws/DEV.md`.

- **Notebook- und Python-Projekte (`fastship`):** Notebooks unter `ship/` pflegen (`ship-watch` beim Entwickeln), vor Commit/Merge `uv run ship-prepare` (`ship-export` + `ship-test` + `ship-clean`) und `uv run chkstyle` ausführen.
- **Rust-Projekte:** `uvx --from 'fastfmt>=0.1.9' fastfmt --check` sowie `cargo test --locked`.
- **Releases mit Fastship (aus sauberem, geprüftem `main`):** `ship-release` (mit `[tool.fastship] release = "tag"`) erstellt und pusht `v<version>`; die zentralen Workflows in `MorsCerta-crypto/ease-workflows` bauen und veröffentlichen beziehungsweise starten das Produktions-Handoff.

Bei Anwendungen startet der erfolgreiche `main`-Lauf die eingerichtete Entwicklungsfreigabe; ein Release-Tag beantragt die Produktionsfreigabe für den erprobten Kandidaten. Bei Bibliotheken startet der Release-Tag die Paketveröffentlichung. Die gemeinsame Regel steht in [WORKFLOW.md](WORKFLOW.md).
<!-- ease-dev:end -->

## Freigabepfad dieses Projekts

Veröffentliche die getestete Bibliothek unter einem numerischen Versionstag `<version>` in GitHub Releases. Die ausgelieferte Version umfasst Notebookquellen und den geprüften Export. Die automatische Veröffentlichung per Tag gehört zum Release-Workflow. GitHub Pages hat einen eigenen Dokumentationsweg.
