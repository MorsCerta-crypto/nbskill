import ast

from fastcore.nbio import mk_cell, new_nb, read_nb, write_nb

import nbskill.skill as nbs


def _exec_exported(nb):
    ns = {}
    code = "\n\n".join(c.source for c in nb.cells if c.cell_type == "code" and "export" in c.directives)
    exec(compile(code, "<exported>", "exec"), ns)
    return ns


def test_tidy_splits_structure_and_preserves_export_ast_and_metadata(tmp_path):
    p = tmp_path / "00_demo.ipynb"
    exp_src = r"""import os
import math
A = 1; B = 2
def _h1(x): return x + 1
def _h2(x): return x + 2
# keep comment
def f1(x): return math.floor(x + A) if os.name else A
def f2(x): return _h1(x)
def f3(x): return _h2(x)
def f4(x): return B + x"""
    exp_cell = mk_cell(exp_src)
    exp_cell.metadata["nbdev"] = {"default_exp": "demo", "export": "true"}
    nb = new_nb([mk_cell("# Title\n\n> Subtitle.\n\nIntro prose.", "markdown"), mk_cell("## Section\nBody prose.", "markdown"), exp_cell])
    write_nb(nb, p)
    raw_before = p.read_text(encoding="utf-8")

    prev = nbs.tidy_nb(p, dry_run=True)
    assert prev.changed and prev.dry_run and p.read_text(encoding="utf-8") == raw_before
    assert {"split-headings", "split-imports", "split-defs"} <= set(prev.actions)
    assert prev.after_narrative < prev.before_narrative

    applied = nbs.tidy_nb(p, dry_run=False)
    assert applied.changed and not applied.dry_run
    out = read_nb(p)
    assert [c.source for c in out.cells[:4]] == ["# Title\n\n> Subtitle.", "Intro prose.", "## Section", "Body prose."]
    exported = [c for c in out.cells if c.cell_type == "code" and "export" in c.directives]
    assert exported[0].source == "import os\nimport math"
    assert exported[0].metadata.get("nbdev", {}).get("default_exp") == "demo"
    assert all("default_exp" not in c.metadata.get("nbdev", {}) for c in exported[1:])
    assert any("A = 1; B = 2" in c.source for c in exported)
    assert any("def _h1" in c.source and "def _h2" in c.source for c in exported)
    assert any("# keep comment\ndef f1" in c.source for c in exported)
    assert ast.dump(ast.parse("\n\n".join(c.source for c in exported))) == ast.dump(ast.parse(exp_cell.source))

    hi_score = tmp_path / "01_score.ipynb"
    two_defs = "\n".join(f"def g{i}(x):\n" + "\n".join(f"    v{k} = x + {k}" for k in range(10)) + "\n    return v9" for i in range(2))
    write_nb(new_nb([mk_cell("#| default_exp sc"), mk_cell(f"#| export\n{two_defs}")]), hi_score)
    sc_res = nbs.tidy_nb(hi_score, dry_run=False)
    assert sc_res.changed and "split-defs" in sc_res.actions and len(read_nb(hi_score).cells) == 3


def test_tidy_extracts_patch_class_preserving_runtime_behavior(tmp_path):
    p = tmp_path / "01_cls.ipynb"
    filler = "\n".join(f"        x_{i} = {i}" for i in range(12))
    cls_src = "#| export\nclass Base:\n    def tag(self): return 'base'\n"
    big_cls = f"""#| export
class Box(Base):
    def __init__(self, v): self._v = v
    @classmethod
    def zero(cls): return cls(0)
    @staticmethod
    def kind(): return 'box'
    @property
    def guarded(self): return self._v
    @guarded.setter
    def guarded(self, v): self._v = v
    def make_inner(self):
        class Inner(Base):
            def tag(self): return super().tag() + '!'
        return Inner().tag()
    @property
    def doubled(self):
{filler}
        return self._v * 2 + x_0
    def label(self):
{filler}
        return f'{{super().tag()}}:{{self._v + x_0}}'
    def bump(self, n=1):
{filler}
        self._v += n + x_0
        return self._v"""
    write_nb(new_nb([mk_cell("#| default_exp clsmod"), mk_cell(cls_src), mk_cell(big_cls)]), p)

    res = nbs.tidy_nb(p, extract_patch=True, dry_run=False)
    assert res.changed and "extract-patch" in res.actions and res.after_narrative < res.before_narrative
    out = read_nb(p)
    imp_cell = next(c for c in out.cells if c.source == "from fastcore.basics import patch")
    assert imp_cell.metadata.get("nbdev") == {"export": "true"}
    cls_cell = next(c for c in out.cells if "class Box(Base):" in c.source)
    assert "__init__" in cls_cell.source and "@classmethod" in cls_cell.source and "@guarded.setter" in cls_cell.source
    assert "def make_inner(" in cls_cell.source and "super().tag()" in cls_cell.source
    assert "def label(" not in cls_cell.source and "def doubled(" not in cls_cell.source
    assert any("@patch(as_prop=True)" in c.source and "def doubled(self: Box):" in c.source for c in out.cells)
    assert any("super(Box, self)" in c.source for c in out.cells)

    ns = _exec_exported(out)
    b = ns["Box"].zero()
    b.guarded = 5
    assert (b.kind(), b.doubled, b.label(), b.bump(2), b.make_inner()) == ("box", 10, "base:5", 7, "base!")

    p_short = tmp_path / "02_short_cls.ipynb"
    short_meths = "\n".join(f"    def m{i}(self, x):\n        y = x + {i}\n        return y" for i in range(6))
    sql_meth = r'''    def sql_query(self, limit):
        q = """SELECT *
FROM items
    WHERE active = 1"""
        f = f"""SELECT *
FROM {self.v}
    LIMIT {limit}"""
        return q, f'''
    write_nb(new_nb([mk_cell("#| default_exp shortcls"),
        mk_cell(f"#| export\nclass Compact:\n    def __init__(self, v): self.v = v\n{short_meths}\n{sql_meth}")]), p_short)
    s_res = nbs.tidy_nb(p_short, extract_patch=True, dry_run=False)
    s_out = read_nb(p_short)
    assert s_res.changed and "extract-patch" in s_res.actions and sum("@patch" in c.source for c in s_out.cells) == 7
    s_ns = _exec_exported(s_out)
    q_res, f_res = s_ns["Compact"]("tbl").sql_query(5)
    assert q_res == "SELECT *\nFROM items\n    WHERE active = 1" and f_res == "SELECT *\nFROM tbl\n    LIMIT 5"

    p_late = tmp_path / "03_late_patch.ipynb"
    write_nb(new_nb([mk_cell("#| default_exp latecls"),
        mk_cell("#| export\nCONST = 7\ndef ping(x): return x + 10\ndef _local():\n    from fastcore.basics import patch\n    return patch"),
        mk_cell(f"#| export\nclass Late:\n    def __init__(self, v): self.v = v\n    def ping(self, x): return ping(x)\n    def CONST(self): return CONST\n{short_meths}"),
        mk_cell("#| export\nfrom fastcore.basics import patch")]), p_late)
    l_res = nbs.tidy_nb(p_late, extract_patch=True, dry_run=False)
    l_out = read_nb(p_late)
    late_cls_c = next(c for c in l_out.cells if "class Late:" in c.source)
    assert "def ping(" in late_cls_c.source and "def CONST(" in late_cls_c.source
    l_ns = _exec_exported(l_out)
    assert l_res.changed and (l_ns["Late"](1).m0(2), l_ns["Late"](1).ping(2), l_ns["Late"](1).CONST()) == (2, 12, 7)


def test_narrative_plan_batch_and_nested_skip_list(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_mod.py").write_text("def test_alpha():\n    assert alpha(2) == 3\n", encoding="utf-8")
    sub = tmp_path / "ship/nested"
    sub.mkdir(parents=True)
    nb1, nb2 = tmp_path / "ship/00_mod.ipynb", sub / "01_extra.ipynb"
    defs = "\n".join(f"def fn_{i}(x):\n    y = x + {i}\n    return y" for i in range(4))
    long_ex = "\n".join(f"v{i} = {i}" for i in range(11)) + "\nassert v10 == 10"
    write_nb(new_nb([mk_cell("#| default_exp mod"), mk_cell("## Core", "markdown"),
        mk_cell(f"#| export\ndef alpha(x):\n    y = x + 1\n    return y\n{defs}"),
        mk_cell("assert alpha(1) == 2"), mk_cell("## Long", "markdown"), mk_cell(long_ex),
        mk_cell("#| hide\nassert alpha(2) == 3"), mk_cell("#| hide\nimport fastship; fastship.ship_export()")]), nb1)
    write_nb(new_nb([mk_cell("#| default_exp extra"), mk_cell("#| export\ndef a(): return 1\ndef b(): return 2\ndef c(): return 3\ndef d(): return 4")]), nb2)

    plan = nbs.narrative_plan(nb1)
    assert not plan.ok and len(plan.runs) == 1 and plan.runs[0].score > 24
    assert len(plan.unintroduced_examples) == 1 and plan.unintroduced_examples[0].kind == "after-prose"
    assert len(plan.hidden_tests) == 1 and len(plan.long_examples) == 1
    assert "alpha" in plan.test_seeds and plan.test_seeds["alpha"][0].test_name == "test_alpha"

    assert nbs.narrative_skip_list(tmp_path) == ["ship/00_mod.ipynb", "ship/nested/01_extra.ipynb"]
    batch = nbs.tidy_nbs(tmp_path / "ship", dry_run=False)
    assert len(batch.changed) == 2
    assert nbs.narrative_skip_list(tmp_path) == ["ship/00_mod.ipynb"]
