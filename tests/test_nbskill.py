from pathlib import Path

import pytest
from fastcore.nbio import mk_cell, new_nb, read_nb, write_nb

import nbskill.skill as nbs
from nbskill.core import parse_cells, source_hash
from nbskill.graph import nb_graph
from nbskill.work import install_skill, install_skill_cli, py_to_cells


def test_public_pyskill_surface():
    expected = {"create_nb", "py_to_nb", "edit_nb", "exec_nb", "exec_nbs",
        "nb_arch", "impact", "trace_path", "nb_map", "generated_owner",
        "chapter_context", "symbol_context", "search_nb", "review_nb",
        "diff_nb", "notebook_state", "cell_semantics"}
    assert set(nbs.__all__) == expected


def test_symbol_context_handles_patch_and_distant_examples(tmp_path):
    nb_path = tmp_path / "00_box.ipynb"
    write_nb(new_nb([
        mk_cell("# Box", "markdown"), mk_cell("> Small container.", "markdown"),
        mk_cell("## Methods", "markdown"), mk_cell("`label` formats a box.", "markdown"),
        mk_cell("#| export\n@patch\ndef label(self: Box): return f'<{self.v}>'"),
        mk_cell("## Later", "markdown"), mk_cell("assert box.label() == '<1>'"),
    ]), nb_path)
    ctx = nbs.symbol_context("Box.label", scope=tmp_path)
    assert ctx.chapter == "Methods"
    assert ctx.examples == []
    assert ctx.distant_examples and ctx.distant_examples[0][0] == "Later"
    rep = nbs.review_nb(nb_path, include_style=False)
    assert "distant-example" in {d.code for d in rep.diagnostics}


def test_review_catches_structural_state_narrative_and_style_errors(tmp_path):
    nb_path = tmp_path / "broken.ipynb"
    write_nb(new_nb([
        mk_cell("#| default_exp broken"),
        mk_cell("### Jump", "markdown"),
        mk_cell("import os\nx = 1; z = 2"),
        mk_cell("y = later(1)"),
        mk_cell("#| eval: false\nonly_disabled = 5"),
        mk_cell("def later(v): return v + only_disabled"),
        mk_cell("#| hide\na = 1"), mk_cell("#| hide\nb = 2"),
        mk_cell("#| hide\nc = 3"), mk_cell("#| hide\nd = 4"),
        mk_cell("try:\n    1 / 0\nexcept ZeroDivisionError:\n    pass\nprint(y)"),
    ]), nb_path)
    rep = nbs.review_nb(nb_path, include_style=True)
    codes = {d.code for d in rep.diagnostics}
    assert {"missing-title-header", "heading-level-jump", "mixed-import-cell", "cell-order",
        "eval-false-dependency", "excessive-hidden-code", "hidden-implementation-run",
        "example-trailing-print", "example-try-except", "semicolon"} <= codes
    assert any(d.source == "chkstyle" and d.code == "semicolon" for d in rep.diagnostics)


def test_exact_id_precedes_prefix(tmp_path):
    path = tmp_path / "ids.ipynb"
    cells = [mk_cell("x = 1"), mk_cell("y = 2")]
    cells[0].id, cells[1].id = "alpha-long", "alpha"
    write_nb(new_nb(cells), path)
    op = dict(op="replace_cell", cell_id="alpha", source="y = 3")
    nbs.edit_nb(path, [op])
    assert [c.source for c in read_nb(path).cells] == ["x = 1", "y = 3"]
    with pytest.raises(ValueError, match="Ambiguous"): nbs.edit_nb(path, [dict(op, cell_id="alp")])


def test_edit_and_exec_track_freshness_and_reject_bad_edits(tmp_path):
    nb_path = tmp_path / "flow.ipynb"
    cells = parse_cells("%%markdown\n## Calc\n---\n%%code\nbase = 20\n---\n%%code\ntotal = base + 1\nassert total == 21")
    write_nb(new_nb(cells), nb_path)
    assert nbs.exec_nb(nb_path, save_outputs=True).ok
    assert nbs.notebook_state(nb_path).counts["clean"] == 2

    cid = read_nb(nb_path).cells[1].id
    with pytest.raises(ValueError, match="not found"): nbs.edit_nb(nb_path, [dict(op="replace_text", cell_id=cid, old="missing", new="x")])
    with pytest.raises(ValueError, match="Stale hash"): nbs.edit_nb(nb_path, [dict(op="replace_text", cell_id=cid, old="20", new="30", expected_hash="000000")])

    res = nbs.edit_nb(nb_path, [dict(op="replace_text", cell_id=cid, old="20", new="30", expected_hash=source_hash("base = 20"))])
    assert res.changed and "+base = 30" in res.diff
    assert [c.state for c in nbs.notebook_state(nb_path).cells] == ["dirty", "stale"]
    assert not nbs.edit_nb(nb_path, [dict(op="move_cell", cell_id=cid, before=cid)]).changed
    assert nbs.edit_nb(nb_path, [dict(op="replace_cell", cell_id=cid, source="Note.", cell_type="markdown")]).changed
    assert parse_cells("%%markdown\n## A\n%%code\nx = 1")[1].cell_type == "code"


def test_install_skill_and_repository_self_review(tmp_path, monkeypatch):
    first, second = install_skill(tmp_path), install_skill(tmp_path)
    assert (first["status"], second["status"]) == ("written", "unchanged")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    ag = install_skill(target="antigravity")
    assert ag["status"] == "written" and ag["path"] == str(tmp_path / ".gemini" / "config" / "skills" / "jupyter-notebooks" / "SKILL.md")
    assert install_skill_cli(["--target", "antigravity"]) == 0
    with pytest.raises(ValueError, match="Unknown target"): install_skill(target="unknown")
    repo_nbs = Path(__file__).resolve().parents[1] / "ship"
    rep = nbs.review_nb(repo_nbs, include_style=True)
    assert rep.diagnostics == [], str(rep)


def test_graph_architecture_impact_and_hybrid_checks(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "acme"\n')
    for d in ("nbs", "acme", "tests"): (tmp_path / d).mkdir()
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("> Base.", "markdown"),
        mk_cell("## Model", "markdown"), mk_cell("`Item` and `base_rate` live here.", "markdown"),
        mk_cell("#| export\nclass Item:\n    def __init__(self, v): self.v = v\ndef base_rate(): return 0.2"),
        mk_cell("#| export extra\ndef extra_fn(): return base_rate()"),
        mk_cell("assert Item(1).v == 1 and base_rate() == 0.2"),
    ]), tmp_path / "nbs/00_core.ipynb")
    write_nb(new_nb([
        mk_cell("#| default_exp app"), mk_cell("# App", "markdown"), mk_cell("> App. See [gone](99_gone.ipynb) and `Item.ghost`.", "markdown"),
        mk_cell("## Flow", "markdown"), mk_cell("Uses star import from `acme.core`.", "markdown"),
        mk_cell("#| export\nfrom acme.core import *"),
        mk_cell("#| export\n@patch\ndef priced(self: Item): return self.v * base_rate()\ndef _dead_helper(): return 0"),
        mk_cell("bad_order = later_call()"),
        mk_cell("def later_call(): return 1"),
    ]), tmp_path / "nbs/01_app.ipynb")
    (tmp_path / "acme/orphan.py").write_text("# AUTOGENERATED! DO NOT EDIT!\n# %% ../nbs/88_deleted.ipynb #deadbeef\nx = 1\n")
    (tmp_path / "tests/test_app.py").write_text("from acme.app import priced\nfrom acme.core import Item\nassert priced(Item(10)) == 2.0\n")

    arch = nbs.nb_arch(tmp_path)
    assert arch.counts["library"] == 2 and arch.counts["tests"] == 1
    assert "nbs/00_core.ipynb" in {m.id for m in arch.hubs}
    g = nb_graph(tmp_path)
    assert "flowchart LR" in g.to_mermaid() and '"package": "acme"' in g.to_json()

    imp = nbs.impact("base_rate", scope=tmp_path)
    assert "tests/test_app.py" in imp.test_files and any(c.startswith("ship-test ") for c in imp.suggested_commands)
    assert nbs.trace_path("01_app", "00_core", scope=tmp_path).found

    ctx = nbs.symbol_context("Item", scope=tmp_path)
    assert any("Item.priced" in p for p in ctx.patches)
    assert nbs.symbol_context("00_core.ipynb#base_rate", scope=tmp_path / "nbs").chapter == "Model"
    assert nbs.symbol_context("Item.__init__", scope=tmp_path / "nbs").chapter == "Model"
    assert not nbs.trace_path("Item", "base_rate", scope=tmp_path).found

    rep = nbs.review_nb(tmp_path / "nbs", include_style=False, include_arch=True)
    codes = {d.code for d in rep.diagnostics}
    # Internal star-import from acme.core is resolved, so `cell-order` still fires!
    assert {"cell-order", "orphan-generated-py", "dead-internal-export", "stale-doc-ref"} <= codes


def test_create_nb_and_exec_nb_saves_and_returns_outputs(tmp_path):
    nb_path = tmp_path / "calc.ipynb"
    spec = (
        "%%markdown\n## Math\n---\n"
        "%%markdown\n`double` doubles a number.\n---\n"
        "%%code\n#| export\ndef double(x): return x * 2\n---\n"
        "%%code\nprint('running')\nans = double(21)\nassert ans == 42\nans"
    )
    preview = nbs.create_nb(nb_path, spec, default_exp="calc", title="Calc", subtitle="Math helpers.", dry_run=True)
    assert preview.dry_run and not nb_path.exists() and preview.exported_symbols == ["double"]

    created = nbs.create_nb(nb_path, spec, default_exp="calc", title="Calc", subtitle="Math helpers.")
    assert nb_path.exists() and created.default_exp == "calc" and created.chapters == ["Math"]
    with pytest.raises(FileExistsError): nbs.create_nb(nb_path, spec)

    res = nbs.exec_nb(nb_path)
    assert res.ok and res.saved
    assert len(res.outputs) == 1
    assert "running" in res.outputs[0].text and "42" in res.outputs[0].text
    assert "running" in str(res) and "42" in str(res)
    assert nbs.notebook_state(nb_path).counts["clean"] == 3
    assert read_nb(nb_path).cells[-1].outputs

    ch = nbs.chapter_context(nb_path, "Math")
    assert "running" in ch.cells[-1].output and "42" in ch.cells[-1].output

    ins = nbs.edit_nb(nb_path, [dict(op="insert_cell", after=created.cell_ids[-1], source="raise RuntimeError('boom')")])
    assert len(ins.inserted_ids) == 1
    fail = nbs.exec_nb(nb_path, save_outputs=False)
    assert not fail.ok and not fail.saved
    assert fail.failure.ename == "RuntimeError" and "boom" in fail.failure.traceback
    assert any(o.is_error and "RuntimeError" in o.text for o in fail.outputs)
    assert not read_nb(nb_path).cells[-1].outputs


def test_py_to_nb_converts_module_sections_percent_and_guards_generated(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "shop"\n')
    (tmp_path / "shop").mkdir()
    (tmp_path / "ship").mkdir()
    (tmp_path / "shop/__init__.py").write_text("")
    (tmp_path / "shop/rates.py").write_text("TAX = 0.2\n")
    py_mod = tmp_path / "shop/billing.py"
    py_mod.write_text(
        '"""Invoice billing helpers.\n\nExtra intro detail.\n"""\n\n'
        "from .rates import TAX\n\n"
        "__all__ = ['gross', 'TAX']\n\n"
        'CURRENCY = "EUR"\n\n'
        "def _round(v): return round(v, 2)\n\n"
        "def internal_only(v):\n    return _round(v)\n\n"
        "def gross(net):\n"
        '    """Apply tax to net amount."""\n'
        "    return _round(net * (1 + TAX))\n\n"
        'if __name__ == "__main__":\n    print(gross(100))\n'
    )
    res = nbs.py_to_nb(py_mod)
    nb_path = Path(res.path)
    assert nb_path == tmp_path / "ship/billing.ipynb"
    assert res.default_exp == "billing"
    assert res.chapters == ["Setup", "internal_only", "gross", "Entry point"]
    nb = read_nb(nb_path)
    sources = [c.source for c in nb.cells]
    assert any("from shop.rates import TAX" in s for s in sources)
    assert any("_all_ = ['TAX']" in s for s in sources)
    assert any("#| exporti\ndef internal_only" in s for s in sources)
    assert any("#| export\ndef gross" in s for s in sources)
    assert any("#| eval: false\nif __name__" in s for s in sources)

    # Add visible examples and run end-to-end with exec_nb + review_nb
    gross_cell = next(c for c in nb.cells if "def gross" in c.source)
    setup_cell = next(c for c in nb.cells if "CURRENCY" in c.source)
    int_cell = next(c for c in nb.cells if "def internal_only" in c.source)
    nbs.edit_nb(nb_path, [
        dict(op="insert_cell", after=setup_cell.id, source='assert CURRENCY == "EUR"\nCURRENCY'),
        dict(op="insert_cell", after=int_cell.id, source="assert internal_only(1.234) == 1.23\ninternal_only(1.234)"),
        dict(op="insert_cell", after=gross_cell.id, source="assert gross(100) == 120.0\ngross(100)"),
    ])
    run = nbs.exec_nb(nb_path)
    assert run.ok and run.saved and any("120.0" in o.text for o in run.outputs)
    rev = nbs.review_nb(nb_path, include_style=False, include_arch=False)
    assert rev.diagnostics == [], str(rev)

    # Section banners and percent format
    sec_cells = py_to_cells("# --- Parsing ---\ndef parse(x):\n    return x.strip()\n# --- Formatting ---\ndef fmt(x):\n    return x.upper()\n", default_exp="txt")
    assert [c.source for c in sec_cells if c.cell_type == "markdown" and c.source.startswith("## ")] == ["## Parsing", "## Formatting"]
    pct_cells = py_to_cells("# %% [markdown]\n## Intro\nHello\n# %% Demo\nx = 1\n", default_exp="pct")
    assert any(c.cell_type == "markdown" and c.source == "## Intro" for c in pct_cells)
    assert any(c.cell_type == "markdown" and c.source == "## Demo" for c in pct_cells)

    # Guard against converting an existing nbdev-generated file
    gen_py = tmp_path / "shop/gen.py"
    gen_nb = tmp_path / "nbs/gen.ipynb"
    nbs.create_nb(gen_nb, default_exp="gen", title="Gen", subtitle="Owner.")
    gen_py.write_text("# AUTOGENERATED! DO NOT EDIT! File to edit: ../nbs/gen.ipynb.\n# %% ../nbs/gen.ipynb #abc\nx = 1\n")
    with pytest.raises(ValueError, match="already generated"): nbs.py_to_nb(gen_py)


def test_split_merge_meta_exec_nbs_and_strict_review(tmp_path):
    nb_path = tmp_path / "00_ops.ipynb"
    nbs.create_nb(nb_path, "#| export\nfrom dataclasses import dataclass\n\n@dataclass\nclass Box:\n    v: int\n\ndef double(x): return x * 2",
        default_exp="ops", title="Ops", subtitle="Edit ops.")
    cid = read_nb(nb_path).cells[-1].id
    sp1 = nbs.edit_nb(nb_path, [dict(op="split_cell", cell_id=cid, at_symbol="Box")])
    assert sp1.changed and len(sp1.inserted_ids) == 1
    c_box = read_nb(nb_path).cells[-1]
    assert c_box.source.startswith("#| export\n@dataclass\nclass Box:")
    sp2 = nbs.edit_nb(nb_path, [dict(op="split_cell", cell_id=c_box.id, at_symbol="double")])
    assert sp2.changed and read_nb(nb_path).cells[-1].source.startswith("#| export\ndef double")
    with pytest.raises(ValueError, match="exactly one"): nbs.edit_nb(nb_path, [dict(op="split_cell", cell_id=c_box.id)])

    m_ids = [read_nb(nb_path).cells[-2].id, read_nb(nb_path).cells[-1].id]
    mg = nbs.edit_nb(nb_path, [dict(op="merge_cells", cell_ids=m_ids)])
    assert mg.changed and read_nb(nb_path).cells[-1].source.count("#| export") == 1
    with pytest.raises(ValueError, match="mixed cell types"):
        nbs.edit_nb(nb_path, [dict(op="merge_cells", cell_ids=[read_nb(nb_path).cells[1].id, read_nb(nb_path).cells[-1].id])])

    sm = nbs.edit_nb(nb_path, [
        dict(op="set_meta", cell_id=read_nb(nb_path).cells[-1].id, meta=dict(nbdev=dict(export="true"), tags=["core"])),
        dict(op="set_meta", meta=dict(custom_flag=True)),
    ])
    assert sm.changed and "# meta:" in sm.diff and "# nb-meta:" in sm.diff
    assert read_nb(nb_path).metadata["custom_flag"] is True
    rm = nbs.edit_nb(nb_path, [dict(op="set_meta", cell_id=read_nb(nb_path).cells[-1].id, meta=dict(nbdev=dict(export=None)))])
    assert rm.changed and "nbdev" not in read_nb(nb_path).cells[-1].metadata

    nb2 = tmp_path / "01_fail.ipynb"
    nbs.create_nb(nb2, "%%code\nx = 1\nx", title="Second", subtitle="Batch.")
    r1 = nbs.exec_nbs(tmp_path)
    r2 = nbs.exec_nbs(tmp_path, only_dirty=True)
    assert r1.ok and len(r1.results) == 2 and r2.ok and len(r2.skipped) == 2
    nbs.edit_nb(nb2, [dict(op="replace_text", cell_id=read_nb(nb2).cells[-1].id, old="x = 1", new="1 / 0")])
    r3 = nbs.exec_nbs(tmp_path, only_dirty=True, stop_on_error=True)
    assert not r3.ok and len(r3.results) == 1 and len(r3.skipped) == 1
    with pytest.raises(RuntimeError): nbs.review_nb(nb2, include_style=False, strict=True)
