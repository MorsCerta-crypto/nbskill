# Development and releases

Use the shared Fastship command below to open a pull request and clean up its branch after the merge. Push a new version tag on the reviewed `main` commit to build and publish the private GitHub release.

See [DEVELOPMENT.md](DEVELOPMENT.md) for setup, tests, and releases and [WORKFLOW.md](WORKFLOW.md) for the shared policy.

<!-- ease-dev:start -->
## Gemeinsamer Entwicklungsablauf

Neue Arbeit beginnt auf einem `pr/<beschreibung>`-Branch vom aktuellen `main`. Führe im Projekt die Pflichtprüfungen aus, merge den geprüften Stand lokal mit einem Merge-Commit nach `main` und pushe `main` direkt nach `origin`.

```sh
git switch main
git pull --ff-only origin main
git merge --no-ff pr/<beschreibung>
git push origin main
git branch -d pr/<beschreibung>
```

Die lokalen Pre-Commit- und Pre-Merge-Hooks prüfen den Stand vor der Übernahme. `main` bleibt auf GitHub gegen Löschen und Force-Push geschützt.

Releases erfolgen aus dem geprüften `main` über Fastship (`ship-release` mit `[tool.fastship] release = "tag"` oder `ship-gh`). Bei Anwendungen startet der erfolgreiche `main`-Lauf die eingerichtete Entwicklungsfreigabe; ein Release-Tag beantragt die Produktionsfreigabe für den erprobten Kandidaten. Bei Bibliotheken startet der Release-Tag die Paketveröffentlichung. Die Projektanleitung nennt die Prüfkommandos, das Ziel und die Voraussetzungen. Die gemeinsame Regel steht in [WORKFLOW.md](WORKFLOW.md).
<!-- ease-dev:end -->

## Freigabepfad dieses Projekts

Veröffentliche die getestete Bibliothek unter einem numerischen Versionstag `<version>` in GitHub Releases. Die ausgelieferte Version umfasst Notebookquellen und den geprüften Export. Die automatische Veröffentlichung per Tag gehört zum Release-Workflow. GitHub Pages hat einen eigenen Dokumentationsweg.
