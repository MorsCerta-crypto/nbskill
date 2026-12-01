# Development and releases

Develop on `pr/<description>` from `main`, run the local checks, and use the workspace tool `ease-pr` to open a pull request, squash-merge it into `main`, and clean the verified branch. Release from clean, verified `main` via Fastship (`ship-release`), which pushes the `v<version>` tag so `package-release.yml` builds and publishes the GitHub release.

See [DEVELOPMENT.md](DEVELOPMENT.md) for setup, tests, and releases and [WORKFLOW.md](WORKFLOW.md) for the shared policy.

<!-- ease-dev:start -->
## Gemeinsamer Entwicklungsablauf

Neue Arbeit beginnt auf einem `pr/<beschreibung>`-Branch vom aktuellen `main`. Führe im Projekt die Pflichtprüfungen aus und committe die beabsichtigten Änderungen. Veröffentliche den sauberen Arbeitscheckout mit dem Workspace-Werkzeug `ease-pr` als Pull Request nach `main`. Warte vor `merge` die erforderlichen Prüfungen und Reviews ab. `ease-pr` verwendet die angemeldete GitHub CLI (`gh auth login`). Die folgenden Befehle laufen aus `ease-ws`; `<projektpfad>` bezeichnet den jeweiligen Arbeitscheckout.

```sh
./ease-pr open --repo <projektpfad> --title "Beschreibung der Änderung" --body-file <pr-text>
./ease-pr merge --repo <projektpfad> --number <pr-nummer>
./ease-pr cleanup --repo <projektpfad> --number <pr-nummer>
```

Die lokalen Pre-Commit-Hooks und die erforderlichen Pull-Request-Prüfungen laufen vor dem Squash-Merge. Das Workspace-Werkzeug speichert den geprüften Branchstand vor dem Merge und bereinigt anschließend nur nachweislich übernommene Branchstände ohne offene Dateien oder zusätzliche Commits. Ist der Arbeitsbranch im aktuellen Checkout aktiv, bleibt dieser nach der Bereinigung ohne Branch auf dem Squash-Commit. Andere Worktrees bleiben erhalten. Aktualisiere den Hauptcheckout auf `main` mit `git pull --ff-only origin main`. Der vollständige Ablauf und der Übernahmenachweis stehen in `WORKFLOW.md`.

### Workspace (`fastws`) und Releases (`fastship`)

- **Workspace-Werkzeuge (aus `ease-ws`):** `make releases` (`ws-releases`) zeigt unveröffentlichte Bibliotheks-Commits, `make dev-link REPO=<projekt>` / `make dev-unlink REPO=<projekt>` verknüpft lokale Bibliotheken editierbar ohne Änderung an `uv.lock`, und `make bump` aktualisiert Abhängigkeiten lokal in isolierten `.worktrees/`.
- **Releases mit Fastship (aus sauberem, geprüftem `main`):**
  - Tag-gesteuerte Bibliotheks- und Produkt-Releases mit `[tool.fastship] release = "tag"`: `ship-release` erstellt und pusht `v<version>` (CI baut und veröffentlicht die Artefakte) und hebt danach lokal die nächste Entwicklungsversion an.
  - Changelog-geführte GitHub-Releases direkt aus `main`: `ship-gh`.

Bei Anwendungen startet der erfolgreiche `main`-Lauf die eingerichtete Entwicklungsfreigabe; ein Release-Tag beantragt die Produktionsfreigabe für den erprobten Kandidaten. Bei Bibliotheken startet der Release-Tag die Paketveröffentlichung. Die gemeinsame Regel steht in [WORKFLOW.md](WORKFLOW.md).
<!-- ease-dev:end -->

## Freigabepfad dieses Projekts

Veröffentliche die getestete Bibliothek unter einem numerischen Versionstag `<version>` in GitHub Releases. Die ausgelieferte Version umfasst Notebookquellen und den geprüften Export. Die automatische Veröffentlichung per Tag gehört zum Release-Workflow. GitHub Pages hat einen eigenen Dokumentationsweg.
