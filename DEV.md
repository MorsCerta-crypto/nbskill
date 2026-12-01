# Development and releases

Develop on `pr/<description>` from `main`, run the local checks, merge locally with `--no-ff` into `main`, and push `main` directly to `origin`. Release from clean, verified `main` via Fastship (`ship-release`), which pushes the `v<version>` tag so `package-release.yml` builds and publishes the GitHub release.

See [DEVELOPMENT.md](DEVELOPMENT.md) for setup, tests, and releases and [WORKFLOW.md](WORKFLOW.md) for the shared policy.

<!-- ease-dev:start -->
## Gemeinsamer Entwicklungsablauf

Neue Arbeit beginnt auf einem `pr/<beschreibung>`-Branch vom aktuellen `main`. Führe im Projekt die Pflichtprüfungen aus, übernimm den geprüften Stand lokal linear per Fast-Forward ohne Merge-Commit nach `main` (falls `main` inzwischen fortgeschritten ist, den Arbeitsbranch zuvor mit `git rebase main` aktualisieren) und pushe `main` direkt nach `origin`.

```sh
git switch main
git pull --ff-only origin main
git merge --ff-only pr/<beschreibung>
git push origin main
git branch -d pr/<beschreibung>
```

Die lokalen Pre-Commit- und Pre-Push-Hooks prüfen den Stand vor Commit und Push. `main` bleibt auf GitHub gegen Löschen und Force-Push geschützt.

### Workspace (`fastws`) und Releases (`fastship`)

- **Workspace-Werkzeuge (aus `ease-ws`):** `make releases` (`ws-releases`) zeigt unveröffentlichte Bibliotheks-Commits, `make dev-link REPO=<projekt>` / `make dev-unlink REPO=<projekt>` verknüpft lokale Bibliotheken editierbar ohne Änderung an `uv.lock`, und `make bump` aktualisiert Abhängigkeiten lokal in isolierten `.worktrees/`.
- **Releases mit Fastship (aus sauberem, geprüftem `main`):**
  - Tag-gesteuerte Bibliotheks- und Produkt-Releases mit `[tool.fastship] release = "tag"`: `ship-release` erstellt und pusht `v<version>` (CI baut und veröffentlicht die Artefakte) und hebt danach lokal die nächste Entwicklungsversion an.
  - Changelog-geführte GitHub-Releases direkt aus `main`: `ship-gh`.

Bei Anwendungen startet der erfolgreiche `main`-Lauf die eingerichtete Entwicklungsfreigabe; ein Release-Tag beantragt die Produktionsfreigabe für den erprobten Kandidaten. Bei Bibliotheken startet der Release-Tag die Paketveröffentlichung. Die gemeinsame Regel steht in [WORKFLOW.md](WORKFLOW.md).
<!-- ease-dev:end -->

## Freigabepfad dieses Projekts

Veröffentliche die getestete Bibliothek unter einem numerischen Versionstag `<version>` in GitHub Releases. Die ausgelieferte Version umfasst Notebookquellen und den geprüften Export. Die automatische Veröffentlichung per Tag gehört zum Release-Workflow. GitHub Pages hat einen eigenen Dokumentationsweg.
