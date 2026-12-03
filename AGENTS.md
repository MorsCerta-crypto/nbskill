# Agent Notes

This is a Fastship notebook-source repository. Edit notebooks in `ship/`, never generated files in `nbskill/`.

## Workflow

- Load `from nbskill.skill import *` and read `doc(nbskill.skill)` for the notebook workflow and authoring guidelines.
- Keep notebooks concise, readable top to bottom, and free of `#| hide` walls.
- After editing notebooks: run `uv run ship-export`, `uv run ship-readme` (if `ship/index.ipynb` changed), `uv run ship-test`, and `uv run python -c "from nbskill.review import check_nb; raise SystemExit(check_nb('ship'))"`.

<!-- ease-workflow:start -->
## Entwicklungsprozess

Es gelten der zentrale Entwicklungsprozess (`ease-ws/WORKFLOW.md`) und die Entwicklungsanleitung (`ease-ws/DEV.md`). Von `main` auf einem Arbeitsbranch entwickeln, lokal mit `fastship` (`ship-prepare` und `chkstyle`, bei Rust `cargo-fastfmt --check`) prüfen und sauber nach `main` integrieren. Branch- und Tag-Schutz läuft über GitHub Rulesets; gemeinsame Workflows liegen in `MorsCerta-crypto/ease-workflows` beziehungsweise `AnswerDotAI/workflows`.
<!-- ease-workflow:end -->
