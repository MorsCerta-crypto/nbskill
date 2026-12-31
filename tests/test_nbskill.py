from pathlib import Path

import pytest
from fastcore.nbio import mk_cell, new_nb, read_nb, write_nb

import nbskill.skill as nbs
from nbskill.core import parse_cells, source_hash
from nbskill.graph import nb_graph
from nbskill.work import install_skill, install_skill_cli, py_to_cells


def test_py_to_nb_and_py_dir_to_nbs_use_ship_dir_and_layers(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\n')
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo/__init__.py").write_text("")
    (tmp_path / "demo/skill.py").write_text("# skipped\n")
    (tmp_path / "demo/core.py").write_text('BASE = 1\n')
    (tmp_path / "demo/app.py").write_text('from .core import BASE\ndef run(): return BASE + 1\n')
    planned = nbs.py_dir_to_nbs(tmp_path / "demo", test_imports=True, export_footer=True, dry_run=True)
    assert [(Path(r.path).parent.name, Path(r.path).name) for r in planned] == [("ship", "00_core.ipynb"), ("ship", "01_app.ipynb")]
    created = nbs.py_dir_to_nbs(tmp_path / "demo", test_imports=True, export_footer=True)
    app_srcs = [c.source for c in read_nb(created[1].path).cells]
    assert any(s.startswith("#| hide\nfrom fastcore.test") for s in app_srcs)
    assert app_srcs[-1] == "#| hide\n#| eval: false\nimport fastship\nfastship.ship_export()"
    assert any("from demo.core import BASE" in s for s in app_srcs)


def test_public_pyskill_surface():
    expected = {"create_nb", "py_to_nb", "py_dir_to_nbs", "edit_nb", "exec_nb", "exec_nbs", "nb_orient", "verify_nb", "nb_arch",
        "impact", "trace_path", "nb_map", "nb_outline", "nb_surface", "generated_owner", "chapter_context", "symbol_context",
        "search_nb", "review_nb", "diff_nb", "notebook_state", "cell_semantics", "tidy_nb", "tidy_nbs", "narrative_plan",
        "narrative_skip_list"}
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
    assert {"missing-title-header", "heading-level-jump", "mixed-imports", "cell-order",
        "eval-false-dependency", "excessive-hidden-code", "hidden-implementation-run",
        "example-trailing-print", "example-try-except", "semicolon"} <= codes
    assert "mixed-import-cell" not in codes
    assert any(d.source == "chkstyle" and d.code == "semicolon" and d.lnhash for d in rep.diagnostics)
    assert "mixed-import-cell" in {d.code for d in nbs.review_nb(nb_path, include_style=False).diagnostics}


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
    for d in ("ship", "acme", "tests"): (tmp_path / d).mkdir()
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("> Base.", "markdown"),
        mk_cell("## Model", "markdown"), mk_cell("`Item` and `base_rate` live here.", "markdown"),
        mk_cell("#| export\nclass Item:\n    def __init__(self, v): self.v = v\ndef base_rate(): return 0.2"),
        mk_cell("#| export extra\ndef extra_fn(): return base_rate()"),
        mk_cell("assert Item(1).v == 1 and base_rate() == 0.2"),
    ]), tmp_path / "ship/00_core.ipynb")
    write_nb(new_nb([
        mk_cell("#| default_exp app"), mk_cell("# App", "markdown"), mk_cell("> App. See [gone](99_gone.ipynb) and `Item.ghost`.", "markdown"),
        mk_cell("## Flow", "markdown"), mk_cell("Uses star import from `acme.core`.", "markdown"),
        mk_cell("#| export\nfrom acme.core import *"),
        mk_cell("#| export\n@patch\ndef priced(self: Item): return self.v * base_rate()\ndef _dead_helper(): return 0"),
        mk_cell("bad_order = later_call()"),
        mk_cell("def later_call(): return 1"),
    ]), tmp_path / "ship/01_app.ipynb")
    (tmp_path / "acme/orphan.py").write_text("# AUTOGENERATED! DO NOT EDIT! File to edit: ../ship/88_deleted.ipynb.\n# %% #deadbeef\nx = 1\n")
    (tmp_path / "tests/test_app.py").write_text("from acme.app import priced\nfrom acme.core import Item\nassert priced(Item(10)) == 2.0\n")

    arch = nbs.nb_arch(tmp_path)
    assert arch.counts["library"] == 2 and arch.counts["tests"] == 1
    assert "ship/00_core.ipynb" in {m.id for m in arch.hubs}
    g = nb_graph(tmp_path)
    assert "flowchart LR" in g.to_mermaid() and '"package": "acme"' in g.to_json()

    imp = nbs.impact("base_rate", scope=tmp_path)
    assert "tests/test_app.py" in imp.test_files
    assert any(c.startswith("ship-test ") for c in imp.suggested_commands)
    assert any(c.startswith("pytest -q ") for c in imp.suggested_commands)
    assert nbs.trace_path("01_app", "00_core", scope=tmp_path).found

    ctx = nbs.symbol_context("Item", scope=tmp_path)
    assert any("Item.priced" in p for p in ctx.patches)
    assert nbs.symbol_context("00_core.ipynb#base_rate", scope=tmp_path / "ship").chapter == "Model"
    assert nbs.symbol_context("Item.__init__", scope=tmp_path / "ship").chapter == "Model"
    assert not nbs.trace_path("Item", "base_rate", scope=tmp_path).found

    rep = nbs.review_nb(tmp_path / "ship", include_style=False, include_arch=True)
    codes = {d.code for d in rep.diagnostics}
    # Internal star-import from acme.core is resolved, so `cell-order` still fires!
    assert {"cell-order", "orphan-generated-py", "dead-internal-export", "stale-doc-ref"} <= codes


def test_create_nb_and_exec_nb_saves_and_returns_outputs(tmp_path):
    nb_path = tmp_path / "calc.ipynb"
    spec = """%%markdown
## Math
---
%%markdown
`double` doubles a number.
---
%%code
#| export
def double(x): return x * 2
---
%%code
print('running')
ans = double(21)
assert ans == 42
ans"""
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
    py_mod.write_text('''\"\"\"Invoice billing helpers.

Extra intro detail.
\"\"\"

from .rates import TAX

__all__ = ['gross', 'TAX']

CURRENCY = "EUR"

def _round(v): return round(v, 2)

def internal_only(v):
    return _round(v)

def gross(net):
    \"\"\"Apply tax to net amount.\"\"\"
    return _round(net * (1 + TAX))

if __name__ == "__main__":
    print(gross(100))
''')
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
        dict(op="insert_cell", after=gross_cell.id, source="assert gross(100) == 120.0\ngross(100)")])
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

    # Guard against converting an existing Fastship-generated file
    gen_py = tmp_path / "shop/gen.py"
    gen_nb = tmp_path / "ship/gen.ipynb"
    nbs.create_nb(gen_nb, default_exp="gen", title="Gen", subtitle="Owner.")
    gen_py.write_text("# AUTOGENERATED! DO NOT EDIT! File to edit: ../ship/gen.ipynb.\n# %% #abc\nx = 1\n")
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
        dict(op="set_meta", meta=dict(custom_flag=True))])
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


def test_fastship_metadata_participation_and_structural_edits(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\n')
    for d in ("ship", "demo"): (tmp_path / d).mkdir()
    nb_path = tmp_path / "ship/00_book.ipynb"
    write_nb(new_nb([
        mk_cell("# Book", "markdown"), mk_cell("> Workbook ops.", "markdown"),
        mk_cell("## Run", "markdown"), mk_cell("Explain run.", "markdown"),
        mk_cell("x = 1", metadata={"nbdev": {"export": "false"}}),
        mk_cell("raise RuntimeError('nb default')"),
        mk_cell("raise RuntimeError('tag')", metadata={"nbdev": {"eval": "true"}, "tags": ["skip-execution"]}),
        mk_cell("#| export other\ndef run(v): return v + 1", metadata={"nbdev": {"eval": "true"}}),
        mk_cell("assert run(1) == 2\nrun(1)", metadata={"nbdev": {"eval": "true"}}),
    ], meta={"nbdev": {"default_exp": "book", "eval": "false"}}), nb_path)

    from nbskill.core import is_exported, notebook_default_exp
    nb = read_nb(nb_path)
    assert notebook_default_exp(nb) == "book" and not is_exported(nb.cells[4])
    res_through = nbs.exec_nb(nb_path, through=nb.cells[7].id[:4], save_outputs=False)
    assert res_through.ok and res_through.executed_ids == [nb.cells[7].id]
    res_full = nbs.exec_nb(nb_path)
    assert res_full.ok and len(res_full.executed_ids) == 2 and len(res_full.skipped_ids) == 3
    assert nbs.exec_nbs(nb_path, only_dirty=True).skipped == [str(nb_path)]
    assert "unsupported-export-target" in {d.code for d in nbs.review_nb(nb_path, include_style=False, include_arch=False).diagnostics}

    split_nb = tmp_path / "ship/01_split.ipynb"
    write_nb(new_nb([
        mk_cell("a = 1\nb = 2", metadata={"nbdev": {"export": "true"}, "tags": ["core"]}),
        mk_cell("#| export\nc = 3\nd = 4"),
        mk_cell("plain = 1\nmore = 2"),
        mk_cell("#| export\nFirst doc.", "markdown"),
        mk_cell("#| export\nSecond doc.", "markdown"),
    ]), split_nb)
    c_meta, c_src, c_plain, m1, m2 = read_nb(split_nb).cells
    ops = [dict(op="split_cell", cell_id=c_meta.id, at_line=2), dict(op="split_cell", cell_id=c_src.id, at_line=3),
        dict(op="split_cell", cell_id=c_plain.id, at_line=2), dict(op="merge_cells", cell_ids=[m1.id, m2.id])]
    nbs.edit_nb(split_nb, ops)
    cells = read_nb(split_nb).cells
    assert cells[1].metadata == {"nbdev": {"export": "true"}, "tags": ["core"]}
    assert "nbdev" not in cells[3].metadata and cells[3].source.startswith("#| export\nd = 4")
    assert "nbdev" not in cells[5].metadata
    assert cells[-1].source.count("#| export") == 1


def test_cell_semantics_and_tool_integration(tmp_path):
    nb_path = tmp_path / "00_workbook.ipynb"
    no_id = mk_cell("tmp_val = 1")
    no_id.pop("id", None)
    write_nb(new_nb([
        mk_cell("#| default_exp wb"),
        mk_cell("# Workbook", "markdown"), mk_cell("> Workbook model.", "markdown"),
        mk_cell("## Workbook", "markdown"),
        mk_cell("Manage and save a workbook.", "markdown"),
        mk_cell("#| export\nimport os"),
        mk_cell("class Workbook:\n    def __init__(self): self.saved = False", metadata={"nbdev": {"export": "true"}}),
        mk_cell("Persist changes with `Workbook.save`.", "markdown", metadata={"nbdev": {"export": "true"}}),
        mk_cell("@patch\ndef save(self: Workbook): self.saved = True; return True", metadata={"nbdev": {"export": "true"}}),
        mk_cell("def open_wb() -> Workbook:\n    return Workbook()", metadata={"nbdev": {"export": "true"}}),
        mk_cell("#| exportd\nwb = open_wb()\nassert wb.save()"),
        mk_cell("def test_save_flag():\n    wb = open_wb()\n    assert wb.save()"),
        no_id,
    ]), nb_path)

    rows = nbs.cell_semantics(nb_path)
    assert "configuration" in rows[0].roles and "heading" in rows[3].roles and "section_description" in rows[4].roles
    assert {"export", "imports"} <= set(rows[5].roles)
    assert {"doc_export", "cell_description"} <= set(rows[7].roles) and rows[7].describes == ["Workbook.save"] and rows[7].belongs_to == ["Workbook"]
    assert rows[8].defines == ["Workbook.save"] and rows[8].belongs_to == ["Workbook"]
    assert {"doc_export", "example", "test"} <= set(rows[10].roles) and "Workbook.save" in rows[10].tests and "Workbook" in rows[10].belongs_to
    assert "test" in rows[11].roles and "Workbook.save" in rows[11].tests
    assert rows[12].roles == ["setup"]

    cls_ctx = nbs.symbol_context("Workbook", scope=nb_path)
    save_ctx = nbs.symbol_context("Workbook.save", scope=nb_path)
    assert {"Workbook.__init__", "Workbook.save"} <= set(cls_ctx.methods)
    assert save_ctx.descriptions and len(save_ctx.tests) == 2
    assert "## Descriptions" in str(save_ctx) and "## Tests" in str(save_ctx)

    assert nbs.search_nb("save", nb_path, role="test").hits
    assert nbs.search_nb(".", nb_path, role="example", class_name="Workbook").hits
    assert nbs.search_nb(".", nb_path, symbol="Workbook.save", relation="tests").hits
    assert nbs.search_nb("tmp_val", nb_path, role="setup").hits
    with pytest.raises(ValueError, match="Unknown relation"): nbs.search_nb(".", nb_path, relation="invalid")

    assert "export:" in str(nbs.nb_map(nb_path))
    brief_map = str(nbs.nb_map(nb_path, brief=True))
    assert len(brief_map.splitlines()) == 1 and "1 ch" in brief_map and "syms" in brief_map
    ch_txt = str(nbs.chapter_context(nb_path, "Workbook"))
    assert "roles=doc_export,example,test" in ch_txt and "tests=Workbook.save" in ch_txt

    blank_nb = new_nb([mk_cell("## Empty", "markdown"), mk_cell("   ", "markdown"), mk_cell("#| export\ndef f(): return 1")])
    assert nbs.cell_semantics(blank_nb)[1].roles == []
    blank_p = tmp_path / "blank.ipynb"
    write_nb(blank_nb, blank_p)
    assert "chapter-missing-explanation" in {d.code for d in nbs.review_nb(blank_p, include_style=False, include_arch=False).diagnostics}


def test_phase1_lnhash_multi_repo_methods_and_handwritten_patches(tmp_path):
    from fastcore.tools import lnhash
    repo_a, repo_b = tmp_path / "lib_a", tmp_path / "app_b"
    for r, pkg in ((repo_a, "lib_a"), (repo_b, "app_b")):
        (r / "ship").mkdir(parents=True)
        (r / pkg).mkdir(parents=True)
        (r / "pyproject.toml").write_text(f'[project]\nname = "{pkg}"\n')
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("> Base.", "markdown"),
        mk_cell("## Box", "markdown"), mk_cell("`Box` holds a value.", "markdown"),
        mk_cell("#| export\nclass Box:\n    def size(self): return 1"),
        mk_cell("assert Box().size() == 1\nBox().size()"),
    ]), repo_a / "ship/00_core.ipynb")
    (repo_b / "app_b/ext.py").write_text("from lib_a.core import Box\n\n@patch\ndef double_size(self: Box): return self.size() * 2\n")

    g = nb_graph([repo_a, repo_b])
    assert any(s.qualname == "Box.size" and s.kind == "method" for s in g.symbols.values())
    assert any(s.qualname == "Box.double_size" and s.kind == "patch" for s in g.symbols.values())
    assert any(e.kind == "patches" and e.src.endswith("::Box.double_size") for e in g.edges)
    imp = nbs.impact("Box", scope=[repo_a, repo_b])
    assert any(p.endswith("app_b/ext.py") for p in imp.handwritten_py)

    ch = nbs.chapter_context(repo_a / "ship/00_core.ipynb", "Box")
    expected_lh = lnhash(1, "#| export")
    assert expected_lh in str(ch)
    ctx = nbs.symbol_context("Box", scope=repo_a)
    assert expected_lh in str(ctx)
    hits = nbs.search_nb("def size", repo_a / "ship")
    assert hits.hits and hits.hits[0].lnhash == lnhash(3, "    def size(self): return 1")
    assert hits.hits[0].lnhash in str(hits)


def test_phase1_review_single_nb_arch_config_summary_and_since(tmp_path):
    import subprocess
    (tmp_path / "ship").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "pkg"\n\n[tool.nbskill]\nignore = ["untested-public-symbol"]\nskip_paths = ["ship/99_skip.ipynb"]\nlayers = ["core", "app"]\n')
    nb_core = tmp_path / "ship/00_core.ipynb"
    nb_app = tmp_path / "ship/01_app.ipynb"
    nb_skip = tmp_path / "ship/99_skip.ipynb"
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("> Core.", "markdown"),
        mk_cell("## Base", "markdown"), mk_cell("Imports app illegally.", "markdown"),
        mk_cell("#| export\nfrom pkg.app import helper\ndef base(): return helper()"),
        mk_cell("assert base() == 1\nbase()"),
    ]), nb_core)
    write_nb(new_nb([
        mk_cell("#| default_exp app"), mk_cell("# App", "markdown"), mk_cell("> App.", "markdown"),
        mk_cell("## Helper", "markdown"), mk_cell("Returns one.", "markdown"),
        mk_cell("#| export\ndef helper(): return 1"),
        mk_cell("assert helper() == 1\nhelper()"),
    ]), nb_app)
    write_nb(new_nb([mk_cell("def broken(:\n    pass")]), nb_skip)

    rep_single = nbs.review_nb(nb_core, include_style=False, include_arch=True)
    assert "forbidden-layer-import" in {d.code for d in rep_single.diagnostics}
    assert "untested-public-symbol" not in {d.code for d in rep_single.diagnostics}
    assert "Rules:" in rep_single.summary()
    rep_dir = nbs.review_nb(tmp_path / "ship", include_style=False, include_arch=True)
    assert all("99_skip.ipynb" not in d.path for d in rep_dir.diagnostics)

    for cmd in (["git", "init", "-b", "main"], ["git", "config", "user.email", "t@e.com"],
        ["git", "config", "user.name", "T"], ["git", "add", "."], ["git", "commit", "-m", "init"]):
        subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True)
    rep_clean = nbs.review_nb(tmp_path / "ship", include_style=False, since="HEAD")
    assert rep_clean.diagnostics == [] and rep_clean.suppressed == []
    nbs.edit_nb(nb_core, [dict(op="insert_cell", after=read_nb(nb_core).cells[-1].id, source="ok = 1")])
    rep_edited = nbs.review_nb(tmp_path / "ship", include_style=False, since="HEAD")
    assert not any(d.code == "forbidden-layer-import" for d in rep_edited.diagnostics) and any(d.code == "forbidden-layer-import" for d in rep_edited.suppressed)
    assert "Legacy (unchanged since HEAD):" in rep_edited.summary()


def test_phase1_exec_subprocess_and_trace_on_error(tmp_path):
    import sys
    from nbskill.execution import _exec_nb_subprocess
    nb_path = tmp_path / "sub.ipynb"
    write_nb(new_nb([mk_cell("x = 21\nx * 2")]), nb_path)
    res = _exec_nb_subprocess(nb_path, Path(sys.executable), chapter=None, through=None,
        save_outputs=True, timeout=None, max_output_chars=800, trace_on_error=False)
    assert res.ok and res.saved and res.outputs and "42" in res.outputs[0].text
    assert nbs.notebook_state(nb_path).counts["clean"] == 1

    fail_nb = tmp_path / "fail_trace.ipynb"
    write_nb(new_nb([mk_cell("def boom(v):\n    y = v + 1\n    return y / 0"), mk_cell("boom(4)")]), fail_nb)
    fail_res = nbs.exec_nb(fail_nb, save_outputs=False, trace_on_error=True)
    assert not fail_res.ok and fail_res.failure.ename == "ZeroDivisionError"


def test_usage_logging_contract(tmp_path, monkeypatch):
    import json
    from nbskill.core import usage_log_path
    assert usage_log_path() is None
    log_p, nb_p = tmp_path / "usage.jsonl", tmp_path / "demo.ipynb"
    write_nb(new_nb([mk_cell("#| default_exp demo"), mk_cell("## Demo", "markdown"), mk_cell("x = 1")]), nb_p)
    cid = read_nb(nb_p).cells[2].id
    monkeypatch.setenv("NBSKILL_USAGE_LOG", str(log_p))

    nbs.review_nb(nb_p, include_style=False, include_arch=False)
    nbs.edit_nb(nb_p, [dict(op="insert_cell", after=cid, source="y = 2")])
    with pytest.raises(ValueError, match="insert_cell"): nbs.edit_nb(nb_p, [dict(op="insert_after", after=cid, source="z = 3")])

    rows = [json.loads(ln) for ln in log_p.read_text(encoding="utf-8").splitlines()]
    assert [r["tool"] for r in rows] == ["review_nb", "edit_nb", "edit_nb"]
    assert rows[1]["params"]["ops"] == ["insert_cell"] and not rows[2]["ok"] and "ValueError" in rows[2]["error"]


def test_usage_logging_suppression_and_subprocess_runner(tmp_path, monkeypatch):
    import json, subprocess, sys
    from nbskill.core import track_usage
    from nbskill.execution import _SUBPROC_RUNNER, _exec_nb_subprocess
    log_p, nb_p = tmp_path / "usage.jsonl", tmp_path / "demo.ipynb"
    write_nb(new_nb([mk_cell(f"import nbskill.core as c, nbskill.skill as nbs\nassert c.usage_log_path() is None\nnbs.nb_map({str(nb_p)!r})")]), nb_p)
    monkeypatch.setenv("NBSKILL_USAGE_LOG", str(log_p))
    assert nbs.exec_nb(nb_p, save_outputs=False).ok
    assert _exec_nb_subprocess(nb_p, Path(sys.executable), chapter=None, through=None,
        save_outputs=False, timeout=None, max_output_chars=800, trace_on_error=False).ok
    @track_usage
    def _boom(): raise RuntimeError("Header:\n  File 'x.py'\nModuleNotFoundError: nbskill")
    with pytest.raises(RuntimeError): _boom()
    rows = [json.loads(ln) for ln in log_p.read_text(encoding="utf-8").splitlines()]
    assert [r["tool"] for r in rows] == ["exec_nb", "_boom"] and "ModuleNotFoundError: nbskill" in rows[1]["error"]
    payload = json.dumps(dict(path=str(nb_p), pkg_parent=str(Path(nbs.__file__).resolve().parents[1]), mark="__M__",
        opts=dict(chapter=None, through=None, save_outputs=False, timeout=None, max_output_chars=800, trace_on_error=False)))
    patch_fn = "import importlib.util\n_o = importlib.util.find_spec\nimportlib.util.find_spec = lambda n, *a, **k: (_ for _ in ()).throw(ModuleNotFoundError('nbskill')) if n == 'nbskill.execution' else _o(n, *a, **k)\n"
    proc = subprocess.run([sys.executable, "-c", patch_fn + _SUBPROC_RUNNER], input=payload, text=True, capture_output=True)
    assert proc.returncode == 0 and "__M__" in proc.stdout


def test_phase1_worktree_tst_flags_batch_lnhash_and_combos(tmp_path, monkeypatch):
    import sys
    from nbskill.execution import _resolve_python
    venv_py = tmp_path / ".venv/bin/python"
    venv_py.parent.mkdir(parents=True)
    venv_py.symlink_to(sys.executable)
    (tmp_path / "fastws.toml").write_text("")
    repo = tmp_path / ".worktrees/demo-wt"
    (repo / "ship").mkdir(parents=True)
    (repo / "demo").mkdir(parents=True)
    (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n\n[tool.fastship]\ntst_flags = "db"\n')
    nb0 = repo / "ship/00_core.ipynb"
    nb1 = repo / "ship/01_app.ipynb"
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("> Base.", "markdown"),
        mk_cell("## Alpha", "markdown"), mk_cell("Returns one.", "markdown"),
        mk_cell("#| export\ndef alpha(): return 1"),
        mk_cell("assert alpha() == 1\nalpha()"),
        mk_cell("## Beta", "markdown"), mk_cell("Doubles alpha.", "markdown"),
        mk_cell("#| export\ndef beta(): return alpha() * 2"),
        mk_cell("assert beta() == 2\nbeta()"),
        mk_cell("#| db\nraise RuntimeError('db only')"),
    ]), nb0)
    write_nb(new_nb([
        mk_cell("#| default_exp app"), mk_cell("# App", "markdown"), mk_cell("> App.", "markdown"),
        mk_cell("#| export\nfrom demo.core import beta"),
        mk_cell("## Run", "markdown"), mk_cell("Calls `beta`.", "markdown"),
        mk_cell("#| export\ndef run(): return beta()"),
        mk_cell("assert run() == 2\nrun()"),
    ]), nb1)

    assert _resolve_python(nb0) == venv_py.parent.resolve() / venv_py.name
    r_skip = nbs.exec_nb(nb0, python=sys.executable)
    assert r_skip.ok and len(r_skip.skipped_ids) == 1
    assert nbs.exec_nbs(nb0, only_dirty=True, python=sys.executable).skipped == [str(nb0)]
    r_force = nbs.exec_nb(nb0, save_outputs=False, python=sys.executable, flags="db")
    assert not r_force.ok and r_force.failure.ename == "RuntimeError"

    ch_batch = nbs.chapter_context(nb0, ["Alpha", "Beta"])
    assert len(ch_batch) == 2 and [c.title for c in ch_batch] == ["Alpha", "Beta"]
    sym_batch = nbs.symbol_context(["alpha", "beta"], scope=repo / "ship")
    assert len(sym_batch) == 2 and any(c.lnhash for c in sym_batch[1].callers)
    imp = nbs.impact("beta", scope=repo)
    assert any(h.lnhash for h in imp.hits)
    tr = nbs.trace_path("01_app", "00_core", scope=repo)
    assert tr.found and any(e.lnhash for e in tr.edges)
    assert "+def run():" in nbs.diff_nb(repo / "ship", ref_a=None)

    monkeypatch.delenv("IN_TEST", raising=False)
    ori = nbs.nb_orient(repo / "ship")
    assert len(ori.map.notebooks) == 2
    ver = nbs.verify_nb(repo / "ship", export=True, since=None, only_dirty=False, python=sys.executable)
    assert ver.ok and (repo / "demo/core.py").is_file()
    owners = nbs.generated_owner([repo / "demo/core.py", repo / "demo/app.py"])
    assert owners[repo / "demo/core.py"] == nb0.resolve() and owners[repo / "demo/app.py"] == nb1.resolve()

    bad_nb = repo / "ship/02_bad.ipynb"
    write_nb(new_nb([
        mk_cell("# Bad", "markdown"), mk_cell("> Flag checks.", "markdown"),
        mk_cell("## Flags", "markdown"), mk_cell("Checks flags.", "markdown"),
        mk_cell("#| db\ndb_only = 7"), mk_cell("#| databse\nval = db_only + 1"),
    ]), bad_nb)
    codes = {d.code for d in nbs.review_nb(bad_nb, include_style=False, include_arch=False).diagnostics}
    assert {"unknown-tst-flag", "flag-cell-dependency"} <= codes


def test_phase2_outline_surface_reexports_layers_and_multi_repo(tmp_path):
    r1, r2 = tmp_path / "lib", tmp_path / "app"
    for d in (r1 / "nbs", r1 / "mylib", r1 / "migrations", r1 / "tests", r2 / "ship"): d.mkdir(parents=True)
    (r1 / "pyproject.toml").write_text('[project]\nname = "mylib"\n[project.scripts]\nmycli = "mylib.cli:main"\n[tool.fastship]\nship_path = "nbs"\ntst_flags = "db"\n')
    (r1 / "migrations/001.sql").write_text("CREATE TABLE IF NOT EXISTS invoices (id INT);\n")
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("## Base", "markdown"),
        mk_cell("Base helper.", "markdown"),
        mk_cell("#| export\ndef _priv(v): return v\ndef compute(x: int) -> int:\n    'Double x.'\n    return _priv(x) * 2"),
    ]), r1 / "nbs/core.ipynb")
    write_nb(new_nb([
        mk_cell("#| default_exp routes"), mk_cell("# Routes", "markdown"), mk_cell("## API", "markdown"),
        mk_cell("Web routes.", "markdown"),
        mk_cell("#| export\nimport os\nfrom mylib import compute\ndef register(app):\n    @app.get('/calc')\n    def calc(): return compute(int(os.getenv('SCALE', '1')))"),
    ]), r1 / "nbs/routes.ipynb")
    (r1 / "mylib/__init__.py").write_text("from .core import *\n")
    (r1 / "tests/test_api.py").write_text("from mylib import compute\nassert compute(3) == 6\n")

    (r2 / "pyproject.toml").write_text('[project]\nname = "myapp"\n')
    write_nb(new_nb([
        mk_cell("#| default_exp main"), mk_cell("# Main", "markdown"), mk_cell("## Run", "markdown"),
        mk_cell("Calls `compute`.", "markdown"),
        mk_cell("#| export\nfrom mylib import compute\ndef run_all(): return compute(5)"),
    ]), r2 / "ship/00_main.ipynb")

    # Private symbols in nb_map & nb_outline with lnhash
    m_pub = nbs.nb_map(r1 / "nbs/core.ipynb")
    m_all = nbs.nb_map(r1 / "nbs/core.ipynb", include_private=True)
    assert "_priv" not in m_pub.notebooks[0].chapters[0].defs and "_priv" in m_all.notebooks[0].chapters[0].defs
    out = nbs.nb_outline(r1 / "nbs/core.ipynb")
    assert len(out.items) == 2 and all(it.lnhash for it in out.items)

    # Runtime surface & nb_orient integration
    surf = nbs.nb_surface(r1)
    assert any("/calc" in r for r in surf.routes) and "SCALE" in surf.env_vars and "invoices" in surf.sql_tables and "mycli" in surf.scripts
    ori = nbs.nb_orient(r1)
    assert "## Surface" in str(ori) and "/calc" in str(ori)

    # __init__.py star re-export resolution, ship_src_dir, convention layers, and multi-repo symbol_context
    g = nb_graph(r1)
    assert "compute" in g.mod_exports.get("mylib", {})
    assert any(e.kind == "tests" and e.confidence == "resolved" and e.path == "tests/test_api.py" for e in g.edges)
    arch = nbs.nb_arch(r1)
    assert arch.suggested_layers == ["core", "routes"]
    ctx = nbs.symbol_context("compute", scope=[r1, r2])
    assert any("00_main.ipynb" in c.path for c in ctx.callers)


def test_phase3_star_import_deps_hygiene_stale_dup_and_api_diff(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import codeskill.apidiff as ca

    (tmp_path / "ship").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "pkg"\ndependencies = ["fastcore"]\n\n[tool.chkstyle]\nnb-narrative-skip = ["ship/01_clean.ipynb"]\n')
    c_out = mk_cell("x = 1")
    c_out["outputs"] = [dict(output_type="stream", text=["/Users/bob/proj/a.py\n", "z" * 20_001, "\nBearer " + "B" * 30])]
    nb0 = tmp_path / "ship/00_a.ipynb"
    write_nb(new_nb([
        mk_cell("#| default_exp a"), mk_cell("# A", "markdown"), mk_cell("> A.", "markdown"),
        mk_cell("## Star", "markdown"), mk_cell("Tests star import and hygiene.", "markdown"),
        mk_cell("#| export\nfrom fastcore.test import *\nimport missing_dep\ntry:\n    import opt_dep\nexcept ImportError:\n    opt_dep = None"),
        mk_cell("#| export\ndef dup_a(xs):\n    if not xs: return []\n    out = []\n    for x in xs:\n        if x > 0:\n            out.append(x + 1)\n    return out\ndef bad_ref(): return ghost_var"),
        mk_cell("try:\n    1 / 0\nexcept Exception:\n    pass\ntry:\n    pass\nfinally:\n    try:\n        1 / 0\n    except Exception:\n        pass"),
        c_out,
    ]), nb0)
    nb1 = tmp_path / "ship/01_clean.ipynb"
    write_nb(new_nb([
        mk_cell("#| default_exp b"), mk_cell("# B", "markdown"), mk_cell("> B.", "markdown"),
        mk_cell("## Dup", "markdown"), mk_cell("Duplicates `dup_a`.", "markdown"),
        mk_cell("#| export\ndef dup_b(items):\n    if not items: return []\n    res = []\n    for it in items:\n        if it > 2:\n            res.append(it + 3)\n    return res"),
        mk_cell("v = 1  # chkstyle: ignore - unused\nassert dup_b([3]) == [6]\ndup_b([3])"),
    ]), nb1)

    fake_api = SimpleNamespace(changes=[SimpleNamespace(kind="removed", object_path="pkg.old", location="pkg/a.py", lineno=3, lnhash="3|ab|", explanation="removed")])
    monkeypatch.setattr(ca, "api_diff", lambda *a, **k: fake_api)
    rep = nbs.review_nb(tmp_path / "ship", include_style=True, include_arch=True, include_api_diff=True)
    codes = {d.code for d in rep.diagnostics}
    assert {"undefined-name", "undeclared-dependency", "output-local-path", "output-bloated", "output-secret",
        "stale-ignore", "stale-narrative-skip", "duplicate-helper", "api-breaking-change"} <= codes
    # Lesson silent-except flags the outer handler (line 3) but skips the finally teardown handler (line 10)
    se_lines = [d.lineno for d in rep.diagnostics if d.code == "silent-except"]
    assert se_lines == [3]
    assert not any("opt_dep" in d.message for d in rep.diagnostics if d.code == "undeclared-dependency")


def test_phase4_reuse_header_readability_py_to_nb_and_coaching(tmp_path):
    import subprocess
    for d in ("ship", "pkg", "tests"): (tmp_path / d).mkdir()
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "pkg"\n')
    nb0 = tmp_path / "ship/00_core.ipynb"
    write_nb(new_nb([
        mk_cell("#| default_exp core"), mk_cell("# Core", "markdown"), mk_cell("> Core.", "markdown"),
        mk_cell("#| export\nimport json\nfrom unittest import mock"),
        mk_cell("## Helpers", "markdown"), mk_cell("Base helper.", "markdown"),
        mk_cell("#| export\ndef norm(s): return s.strip()\n@mock.patch('pkg.x')\ndef patched_call(): return 1"),
        mk_cell("sample_fix = norm(' hi ')\ndef make_sample(): return sample_fix"),
        mk_cell("## Consumer", "markdown"), mk_cell("Uses `norm`.", "markdown"),
        mk_cell("#| export\ndef use_norm(s):\n    'Clean s.'\n    return norm(s)"),
    ]), nb0)

    # 1. chapter_context reuse header + mock.patch not misclassified as HTTP route
    ch = nbs.chapter_context(nb0, "Consumer")
    assert "json" in ch.available_imports and "norm" in ch.prior_helpers
    assert {"sample_fix", "make_sample"} <= set(ch.test_fixtures)
    hdr_lines = [l for l in str(ch).split("---", 1)[0].splitlines() if l.strip()]
    assert len(hdr_lines) < 20 and "## Available in notebook" in str(ch)
    assert not any("patched_call" in r for r in nbs.nb_surface(tmp_path).routes)

    # 2. Diff-scoped readability checks active only with `since=`
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "t@e.st"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=tmp_path, check=True)
    nbs.edit_nb(nb0, [dict(op="insert_cell", after=read_nb(nb0).cells[-1].id, source=(
        "#| export\ndef bad_fn(a, b, c, d, e, f, g):\n    if a:\n        for x in b:\n            if x:\n                with c: return x"))])
    codes_all = {d.code for d in nbs.review_nb(nb0, include_style=False, include_arch=False).diagnostics}
    codes_diff = {d.code for d in nbs.review_nb(nb0, include_style=False, include_arch=False, since="HEAD").diagnostics}
    assert not ({"deep-nesting", "too-many-params", "missing-doc"} & codes_all)
    assert {"deep-nesting", "too-many-params", "missing-doc"} <= codes_diff

    # 3. py_to_nb: honest TODO prose, call-graph chapter grouping, and tests/ seed hints
    (tmp_path / "pkg/parse.py").write_text(
        'def parse_cell(s): return s.strip()\n\ndef parse_row(line):\n    return [parse_cell(c) for c in line.split(",")]\n\ndef other(): return 1\n')
    (tmp_path / "tests/test_parse.py").write_text("from pkg.parse import parse_row\ndef test_row(): assert parse_row('a, b') == ['a', 'b']\n")
    conv = nbs.py_to_nb(tmp_path / "pkg/parse.py")
    conv_nb = read_nb(conv.path)
    md_txts = [c.source for c in conv_nb.cells if c.cell_type == "markdown"]
    assert not any("implementation." in t for t in md_txts) and any("TODO:" in t for t in md_txts)
    assert conv.chapters == ["parse_row", "other"]
    assert any("tests/test_parse.py::test_row" in t for t in md_txts)

    # 4. narrative_plan structural coaching: @patch candidate + split suggestion
    big_nb = tmp_path / "ship/01_big.ipynb"
    big_cells = [mk_cell("#| default_exp big"), mk_cell("# Big", "markdown"), mk_cell("> Big.", "markdown"),
        mk_cell("## Fat", "markdown"), mk_cell("Big class.", "markdown"),
        mk_cell("#| export\nclass Fat:\n" + "\n".join(f"    def m{i}(self): return {i}" for i in range(6)))]
    for i in range(9):
        big_cells += [mk_cell(f"## Sec{i}", "markdown"), mk_cell("Desc.", "markdown"), mk_cell(f"#| export\ndef f{i}(): return {i}")]
    write_nb(new_nb(big_cells), big_nb)
    plan = nbs.narrative_plan(big_nb)
    assert any("Fat" in q.detail for q in plan.patch_candidates) and plan.split_suggestions


def test_review_nb_list_gitignore_early_since_and_target_venv_deps(tmp_path, monkeypatch):
    import subprocess
    from nbskill.core import handwritten_py_paths
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\ndependencies = ["cadquery-ocp-novtk==7.9"]\n')
    (tmp_path / ".gitignore").write_text("artifacts/\n")
    (tmp_path / "ship").mkdir()
    (tmp_path / "artifacts/sub").mkdir(parents=True)
    (tmp_path / "artifacts/sub/ignored.py").write_text("def noise(): return 1\n")
    # Synthetic target .venv dist-info mapping top-level `OCP` -> `cadquery-ocp-novtk`
    sp = tmp_path / ".venv/lib/python3.13/site-packages"
    di = sp / "cadquery_ocp_novtk-7.9.dist-info"
    di.mkdir(parents=True)
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").write_text("#!/bin/sh\n")
    (di / "METADATA").write_text("Metadata-Version: 2.1\nName: cadquery-ocp-novtk\nVersion: 7.9\n")
    (di / "top_level.txt").write_text("OCP\n")
    nb_a = tmp_path / "ship/00_a.ipynb"
    nb_b = tmp_path / "ship/01_b.ipynb"
    write_nb(new_nb([mk_cell("#| default_exp a"), mk_cell("# A", "markdown"), mk_cell("> A.", "markdown"),
        mk_cell("## Cad", "markdown"), mk_cell("Uses OCP.", "markdown"),
        mk_cell("#| export\nimport OCP\ndef build(): return OCP"), mk_cell("assert build() is not None")]), nb_a)
    write_nb(new_nb([mk_cell("#| default_exp b"), mk_cell("# B", "markdown"), mk_cell("> B.", "markdown"),
        mk_cell("## Bad", "markdown"), mk_cell("Undeclared dep.", "markdown"),
        mk_cell("#| export\nimport missing_third_party_pkg\ndef run(): return missing_third_party_pkg"),
        mk_cell("assert run() is not None")]), nb_b)
    for cmd in (["git", "init", "-b", "main"], ["git", "config", "user.email", "t@e.com"],
        ["git", "config", "user.name", "T"], ["git", "add", "."], ["git", "commit", "-m", "init"]):
        subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True)

    # 1. gitignore-aware discovery skips gitignored artifacts/
    assert not any("artifacts" in str(p) for p in handwritten_py_paths(tmp_path))
    # 2. list[Path] support + target-.venv distribution resolution (`OCP` resolved, `missing_third_party_pkg` flagged)
    rep_list = nbs.review_nb([nb_a, nb_b], include_style=False, include_arch=False)
    assert rep_list.path == "2 notebook(s)" and set(rep_list.metrics) == {"ship/00_a.ipynb", "ship/01_b.ipynb"}
    undecl = [(d.path, d.message) for d in rep_list.diagnostics if d.code == "undeclared-dependency"]
    assert len(undecl) == 1 and undecl[0][0] == "ship/01_b.ipynb" and "OCP" not in str(undecl)
    assert nbs.review_nb([], include_style=False).ok
    # 3. `since=` skips unchanged notebooks before running chkstyle / AST checks
    seen_chk = []
    import nbskill.review as rev_mod
    orig_chk = rev_mod._run_chkstyle
    monkeypatch.setattr(rev_mod, "_run_chkstyle", lambda nb_p, *a, **kw: (seen_chk.append(nb_p.name) or orig_chk(nb_p, *a, **kw)))
    nbs.edit_nb(nb_a, [dict(op="insert_cell", after=read_nb(nb_a).cells[-1].id, source="x = 1")])
    rep_since = nbs.review_nb(tmp_path / "ship", include_style=True, include_arch=False, since="HEAD")
    assert seen_chk == ["00_a.ipynb"] and set(rep_since.metrics) == {"ship/00_a.ipynb"}


