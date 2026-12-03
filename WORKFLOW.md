# Gemeinsamer Entwicklungs- und Releaseprozess

Diese Regel gilt für den Workspace, die Plattform, Libraries und alle Produkte. `ease-ws/WORKFLOW.md` ist die gemeinsame Quelle. `make policy-sync` verteilt die Regel und die zugehörigen Prüfungen. `make policy-check` erkennt Abweichungen. In `DEV.md` stehen die konkreten Entwicklungs-, Prüf- und Releasekommandos des Projekts.

## Bedeutung der Branches

| Branch | Verbindliche Bedeutung |
| --- | --- |
| `main` | Geschützter Standardbranch und dauerhafter Quellstand für Entwicklung und Releases. |
| `pr/<issue>-<beschreibung>` | Arbeitsbranch für ein Feature oder eine Korrektur. Parallele Arbeiten erhalten eigene Branches und Worktrees. |
| `deployed/dev`, `deployed/prod` | Ausschließlich von rsc verwaltete Deploymentreferenzen für Produkte. Sie werden nach erfolgreicher Laufzeitprüfung aktualisiert. Libraries benötigen diese Referenzen nicht. |

Branches benennen Quellstände. Laufzeitumgebungen, Berechtigungen und Secrets werden gesondert konfiguriert. Kein Merge, Commit oder Push auf einen Quellbranch löst ein Produktionsdeployment aus.

## Featureentwicklung und Freigabe

1. Einen Arbeitsbranch `pr/<beschreibung>` vom aktuellen `main` erstellen. Für parallele Arbeit einen eigenen Worktree verwenden und offene Dateien im bisherigen Worktree belassen.
2. Die Projektprüfungen aus `DEV.md` lokal ausführen. Unfertige Funktionen bleiben im Arbeitsbranch oder hinter einem standardmäßig deaktivierten Featureflag. Featureflags setzen ein kompatibles Datenbankschema voraus.
3. Den geprüften und committeten Arbeitsbranch mit `ease-pr open` als Pull Request nach `main` veröffentlichen. Nach den erforderlichen Prüfungen und Reviews mit `ease-pr merge` per Squash-Merge übernehmen und anschließend mit `ease-pr cleanup` bereinigen. Die lokalen Pre-Commit-Hooks laufen vor der Veröffentlichung. Den Hauptcheckout auf `main` anschließend mit `git pull --ff-only origin main` aktualisieren.
4. Releases erfolgen aus einem geprüften Commit in `main` mit Fastship (`ship-release` mit `[tool.fastship] release = "tag"` oder `ship-gh`). Verbraucher übernehmen neue Libraryversionen über einen eigenen Arbeitsbranch mit aktualisiertem Lockfile. Veröffentlichte Tags und Releases bleiben unveränderlich.

Das Workspace-Werkzeug `ease-pr` übernimmt das Veröffentlichen des Arbeitsbranches, den Pull Request, den Squash-Merge und die geprüfte Branch-Bereinigung. Fastship übernimmt mit `ship-release` beziehungsweise `ship-gh` die Release-Schritte. Änderungen an mehreren Repositories behalten vor der Integration denselben Arbeitsbranchnamen.

Die lokalen Guards schützen `main` gegen Löschen, veröffentlichte Tags gegen Überschreiben oder Löschen sowie die rsc-Deploymentreferenzen (`deployed/dev`, `deployed/prod`). Auf GitHub schützt das Ruleset `main` gegen Löschen und Force-Push. Änderungen werden mit `ease-pr` über Pull Requests per Squash-Merge übernommen. Der rsc-Deployer schreibt ausschließlich seine Deploymentreferenzen.

CI prüft Pushes auf `main` sowie Pull Requests aus dem Lockfile über zentrale wiederverwendbare Workflows aus `MorsCerta-crypto/ease-workflows`, führt gestufte Schnellprüfungen (Stil via `chkstyle`/`fastfmt`, Fastship-Hygiene via `ship-clean` und `ship-export`, Tests via `ship-test`/`pytest` mit aktiviertem `uv`-Cache) aus und prüft bei Fastship-Projekten den abweichungsfreien Notebook-Export. Der Lauf auf `main` baut und prüft den tatsächlichen Merge-Stand für das Entwicklungsdeployment. Ein vorheriger Prüfnachweis gilt nur für denselben Quellbaum und dieselben Build-Eingaben.

Prüfjobs erhalten `contents: read` (sowie `id-token: write` für kurzlebige OIDC-Anmeldungen) und speichern Checkout-Zugangsdaten nicht. Private interne Abhängigkeiten und Container-Images werden über Google Cloud Artifact Registry (`ease-artifacts`, Region `europe-west3`) bezogen; CI authentifiziert sich schlüssellos per Google Cloud Workload Identity Federation (OIDC) ohne langlebige Cloud-Secrets in GitHub. Übergangsweise noch per Git referenzierte private Quellen verwenden kurzlebige, minimal berechtigte Lesetokens. Schreibrechte sind auf den jeweiligen Freigabejob begrenzt.

Eine Änderung über mehrere Repositories verwendet in allen denselben Branchnamen. Die gemeinsame Prüfung verwendet genau diese Stände. Libraries werden zuerst integriert und veröffentlicht; Verbraucher pinnen anschließend den veröffentlichten Tag im Lockfile vor ihrem Merge nach `main`.

## Dev- und Produktionsdeployment

Bei einem Produkt startet ein erfolgreicher Lauf auf `main` das Entwicklungsdeployment, sobald Registry, rsc-Release-Dienst und Zielumgebung eingerichtet sind. Ein Release-Tag auf einem geprüften Commit in `main` startet die Produktionsfreigabe für denselben Kandidaten. rsc führt den Produktionsrollout nach der Freigabe aus. Bis die Voraussetzungen erfüllt sind, endet der Ablauf beim Prüfen und Bauen. In `DEV.md` stehen Tagformat, Startbedingung, Ziel und Einrichtungsstand.

Ein Produktrelease bindet Produktcommit, SDK- und Vertragsversion, Lockfiles, Manifest, Migrationsprüfsummen und Image-Digests. Aus dem freigegebenen Quellstand wird genau ein Kandidat gebaut. Dev und Prod verwenden denselben Kandidaten und dieselben Image-Digests, aber getrennte Konfigurationen und Infrastrukturpläne.

Den Kandidaten für die gemeinsamen Umgebungen Dev und Prod baut CI aus einem sauberen Checkout des Kandidatencommits. Ein auf einem Entwicklungsrechner gebautes Image ist dort kein Kandidat. Lokale Compose-Umgebungen sind davon nicht betroffen.

Die Zielplattform ist Google Cloud (`europe-west3`, Frankfurt) mit drei strikt getrennten Projekten (`ease-artifacts`, `ease-dev`, `ease-prod`), Cloud Run (Services, Jobs, Worker Pools; isolierte Compute-Engine-Sandbox nur bei nachgewiesenem Bedarf), Cloud SQL PostgreSQL 17, Cloud Storage, Google Cloud Secret Manager und unveränderlichen Artifact-Registry-Digests (`@sha256:...`). Laufzeitprozesse nutzen pro Produkt und Umgebung einen eigenen GCP Service Account; Plattform-Defaults werden aus Manifest und Umgebung abgeleitet statt manuell gepflegt.

Dev (`ease-dev`) verwendet synthetische Daten, eigene Datenbanken, Buckets, Worker-Queues, Dienstidentitäten, Secret-Versionen und Test-Mailziele. Die zentralen Core-, Identitäts- und Zahlungsdienste benötigen ebenfalls getrennte Testkonfigurationen. Entwicklungsprozesse erhalten keine Produktionszugänge.

rsc prüft den Kandidaten in Dev. Erst vollständige, dem Kandidaten zugeordnete Abnahmen und eine erneute persönliche MFA-Freigabe erlauben Produktion. Ein Merge nach `main` ersetzt diese Freigabe nicht. Beim Betrieb mehrerer verantwortlicher Personen muss eine andere Person die Produktion freigeben.

Der rsc-Releasestatus ist der maßgebliche Betriebsnachweis. Er hält Kandidat, Umgebung, Plan, Freigabe, Prüfnachweise und Ergebnis fest. Die zusätzlichen Referenzen `deployed/dev` und `deployed/prod` erleichtern die Git-Navigation. Fehlgeschlagene Git-Veröffentlichungen werden ohne erneutes Deployment wiederholt. Bereits gespeicherte Veröffentlichungen auf die alten Quellbranch-Ziele werden unter der Deploymentsperre auf die neuen Referenzen umgestellt und als eigenes Ereignis protokolliert. Historische veröffentlichte Ereignisse bleiben unverändert.

Nach dem Rollout müssen Readiness, fachliche Probe und Workerzustand zum konkreten Kandidaten passen. Ein Anwendungsrollback ist nur mit kompatiblem Schema zulässig. Ein Backup-Restore ist ein gesonderter, geprüfter Betriebsablauf.

## Library-Releases

Ein unveränderlicher Release-Tag startet Build, Installationsprobe und Veröffentlichung einer Bibliothek. Der Workflow prüft, dass der Tag zu der Paketversion passt und auf einen geprüften Commit in `main` zeigt. Bestehende Tagformate bleiben gültig.

Alle internen Bibliotheken bleiben privat (keine Veröffentlichung auf dem öffentlichen PyPI). Sie veröffentlichen die geprüften Wheels nach isolierter Installations- und Importprobe im privaten Google Cloud Artifact Registry Python-Repository (`europe-west3-python.pkg.dev/ease-artifacts/ease-python/simple/`) sowie am privaten GitHub-Release ihres Repositorys. Nur der Publish-Job erhält `contents: write` beziehungsweise Schreibrechte per Workload Identity Federation auf `ease-python`. Testläufe bauen und prüfen dieselben Artefakte ohne Veröffentlichung.

Fastship bereitet Release-Notizen vor und kann GitHub-Releases mit den bereits geprüften Artefakten anlegen. Wenn der Tag-Workflow die Veröffentlichung übernimmt, startet Fastship keinen zweiten Upload. In `DEV.md` stehen das Buildkommando, das Tagformat, das Ziel und der Einrichtungsstand.

## Kompatibilität und Prüfpflichten

Jedes Produkt hält seine eigene Releasefolge und gesperrten Abhängigkeiten. SDK-Paketversion, API-Vertrag, Datenbankschema und Jobformat werden getrennt versioniert. Eine Versionsabweichung ist nur mit nachgewiesener Kompatibilität freigegeben.

SDK- und Core-Änderungen benötigen Verbraucherprüfungen gegen die unterstützten Vertragsversionen. Vor einem Produktupgrade werden dessen eigener Start, Datenbankzugriff, Berechtigungen und Worker geprüft. Zentral relevante Änderungen benötigen gemeinsame Abnahmen mit betroffenen Produkten.

Core unterstützt die Vertragsversionen der aktuellen und der vorherigen SDK-Minor-Version. Ein Produkt außerhalb dieses Fensters aktualisiert sein SDK vor seiner nächsten Freigabe.

Ein Produkt verwendet Funktionen oder Daten eines anderen Produkts ausschließlich über einen im Manifest deklarierten Vertrag und die zentrale Austauschschicht von Core. Direkte Zugriffe auf Datenbank, Bucket oder Secrets eines anderen Produkts sind verboten. Daten eines Benutzers überschreiten eine Produktgrenze nur mit seiner ausdrücklichen, widerrufbaren Zustimmung. Das anbietende Produkt prüft vor seiner Freigabe die Verträge seiner deklarierten Verbraucher.

Migrationen zunächst additiv ausrollen, Daten nachziehen und Verbraucher umstellen. Alte Strukturen erst nach der Übergangsphase entfernen. Alte und neue Worker müssen gespeicherte Jobs während des Rollouts verarbeiten können. Destruktive Änderungen benötigen eine eigene Freigabe und einen geprüften Wiederherstellungsweg.

Für KI-Funktionen sind sowohl Google Cloud Vertex AI (EU-Region `europe-west3`, schlüssellos über den jeweiligen GCP Service Account) als auch Mistral AI (direkte EU-API) ausdrücklich wählbar; es gibt keinen stillen automatischen Providerwechsel. Auftragsverarbeitungsverträge (AVV/CDPA), Unterauftragsverarbeiter und Drittlandtransfer-Nachweise für beide Provider werden zentral in `rsc` überwacht und gepflegt.

Produktfreigaben benötigen entsprechend ihrem Vertrag insbesondere Prüfungen für Anmeldung, Mandantentrennung, Zahlung beziehungsweise Kontingente, Storage, Worker-Wiederholungen, frische und bestehende Datenbanken, Export, Löschung und Restore. Nicht ausgeführte oder synthetische Providerprüfungen werden ausdrücklich benannt und gelten nicht als reale Betriebsabnahme.

## Offene Arbeit erhalten

Offene Branches und Worktrees sind zulässiger Arbeitsbestand. Der Workspace-Report unterscheidet Arbeitsdateien, unveröffentlichte Commits und bereits übernommene Änderungen.

Vor dem Entfernen eines Branches oder Worktrees müssen Dateien gesichert und die Änderungen nachweislich übernommen sein. Nach einem Squash-Merge dient der gemergte Pull Request als Nachweis: Sein Ziel ist `main`, seine gemergte Headrevision entspricht dem zu entfernenden Branch und sein Squash-Commit ist auf `main` enthalten. `ease-pr merge` speichert die geprüfte Branchspitze vor dem Merge im Git-Verzeichnis und bestätigt anschließend den Squash-Commit. `ease-pr cleanup` verwendet diesen Nachweis und prüft lokale und entfernte Branchspitzen erneut. Zusätzliche Commits, offene Dateien und andere Worktrees bleiben erhalten. Ohne passenden Nachweis bleibt der Branch erhalten. `git branch -d` erkennt Squash-Merges anhand der Abstammung nicht zuverlässig; pauschales `git branch -D` ist kein Ersatz für den Übernahmenachweis. Es gibt keine pauschale Löschung nach Branchname oder Alter.

Git-Bundles sichern referenzierte Commits, aber keine offenen Dateien. Nicht committete und unversionierte Dateien benötigen eine zusätzliche Sicherung. Ignorierte Daten, Zugangsdaten und lokale Datenbanken werden über ihre eigenen geschützten Sicherungsverfahren erhalten.

Zusätzliche Worktrees liegen im Verzeichnis `.worktrees` des Repositories oder in einem anderen dauerhaften Verzeichnis. `/tmp` und `/private/tmp` sind dafür nicht zulässig, weil das Betriebssystem sie bereinigt. Commits eines Arbeitsbranches werden spätestens am Ende des Arbeitstags gepusht.

## Einrichtung und Kontrolle

In einem einzelnen Checkout aktiviert `python3 .github/workflow_guard.py install` die lokalen Branch-Guards und erhält die bisher konfigurierten Hookprüfungen. Der Installer ist wiederholbar. Im Workspace installiert `make hooks` die Guards für alle Repositories. Bestehende Branches, Arbeitsdateien und zusätzliche Worktrees werden dabei nicht verändert.

`python3 .github/workflow_guard.py check` prüft die zentrale Regelkopie lokal. Ein vorhandenes `.github/quick-checks.sh` bündelt schnelle lokale Projektprüfungen. Umfang, Fastship-Kommandos, zentrale Workflows (`MorsCerta-crypto/ease-workflows`) und Betriebswerkzeuge (`solvegcp`) stehen in `ease-ws/DEV.md`.

Änderungen an dieser Regel erfolgen zentral im Workspace. Anschließend `make policy-sync`, `make policy-check` und `make test` ausführen und die Änderungen in den betroffenen Repositories jeweils reviewen und übernehmen. Das Synchronisieren veröffentlicht keinen Code und verändert keine GitHub-Einstellungen.
