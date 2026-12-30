#!/usr/bin/env python3
"Reproducible benchmark and before/after evaluator for `nbskill` across workspace repos."

from __future__ import annotations

import argparse, importlib, json, os, sys, time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["NBSKILL_USAGE_LOG"] = "off"

DEFAULT_REPOS = ("nbskill", "docai", "ease-sdk", "ease-ui", "steuerberater-platform")
_BATCH_TOOLS = frozenset({"diff_nb", "generated_owner", "symbol_context", "chapter_context"})
_ORIENT_TOOLS = frozenset({"nb_arch", "nb_map", "review_nb"})
_VERIFY_PAIRS = frozenset({("edit_nb", "exec_nb"), ("exec_nb", "review_nb")})


@contextmanager
def _count_disk_reads():
    "Count actual `fastcore.nbio.read_nb` disk parses across all loaded modules."
    import fastcore.nbio as nbio
    try: importlib.import_module("chkstyle.core")
    except ModuleNotFoundError: pass
    orig = nbio.read_nb
    state = {"count": 0}
    def wrapped(*args, **kwargs):
        state["count"] += 1
        return orig(*args, **kwargs)
    patched = []
    for mod in list(sys.modules.values()):
        if mod is None: continue
        try:
            if getattr(mod, "read_nb", None) is orig:
                setattr(mod, "read_nb", wrapped)
                patched.append(mod)
        except Exception: continue
    try: yield state
    finally:
        for mod in patched: setattr(mod, "read_nb", orig)


def _eval_repo(repo_dir: Path) -> dict:
    from nbskill import graph as nbg, review as nbr
    from nbskill.core import notebook_paths
    ship_dir = repo_dir / "ship"
    target = ship_dir if ship_dir.is_dir() else repo_dir
    nbs = notebook_paths(target)
    nbg._GRAPH_CACHE.clear()
    with _count_disk_reads() as counter:
        t0 = time.monotonic()
        rep = nbr.review_nb(target)
        ms = round((time.monotonic() - t0) * 1000)
    by_code = dict(sorted(Counter(d.code for d in rep.diagnostics).items()))
    samples = {}
    for d in rep.diagnostics:
        lst = samples.setdefault(d.code, [])
        if len(lst) < 5: lst.append(str(d))
    g = nbg.nb_graph(target)
    calls_res = sum(e.kind == "calls" and e.confidence != "ambiguous" for e in g.edges)
    calls_amb = sum(e.kind == "calls" and e.confidence == "ambiguous" for e in g.edges)
    tests_res = sum(e.kind == "tests" and e.confidence != "ambiguous" for e in g.edges)
    tests_amb = sum(e.kind == "tests" and e.confidence == "ambiguous" for e in g.edges)
    graph = dict(modules=len(g.modules), symbols=len(g.symbols), edges=len(g.edges),
        calls_resolved=calls_res, calls_ambiguous=calls_amb, tests_resolved=tests_res, tests_ambiguous=tests_amb)
    return dict(repo=repo_dir.name, nb_count=len(nbs), review_ms=ms, read_nb_calls=counter["count"],
        reads_per_nb=round(counter["count"] / len(nbs), 2) if nbs else 0.0,
        diag_total=len(rep.diagnostics), diag_by_code=by_code, diag_samples=samples, graph=graph)


def _eval_probes() -> dict:
    from fastcore.nbio import mk_cell, new_nb, write_nb
    from nbskill.execution import _resolve_python, exec_nb
    with TemporaryDirectory() as tmp:
        ws = Path(tmp)
        venv_py = ws / ".venv" / "bin" / "python"
        venv_py.parent.mkdir(parents=True)
        venv_py.write_text("#!/bin/sh\n", encoding="utf-8")
        (ws / "fastws.toml").write_text("", encoding="utf-8")
        wt_repo = ws / ".worktrees" / "demo-task"
        (wt_repo / "ship").mkdir(parents=True)
        (wt_repo / "pyproject.toml").write_text('[project]\nname = "demo"\n\n[tool.fastship]\ntst_flags = "db"\n', encoding="utf-8")
        nb_p = wt_repo / "ship" / "00_core.ipynb"
        nb = new_nb([mk_cell("# Demo\n\n> Probe notebook.", cell_type="markdown"),
            mk_cell("x = 2 + 2\nassert x == 4"),
            mk_cell("#| db\nraise RuntimeError('db flag should be skipped')")])
        write_nb(nb, nb_p)
        resolved = _resolve_python(nb_p)
        worktree_ok = resolved == (venv_py.parent.resolve() / venv_py.name)
        res = exec_nb(nb_p, save_outputs=False, python=sys.executable)
        tst_flags_ok = res.ok and len(res.skipped_ids) >= 1
    return dict(worktree_venv_resolved=worktree_ok, tst_flags_skipped=tst_flags_ok)


def _parse_ts(ts: str) -> float:
    try: return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception: return 0.0


def _eval_usage_log(log_path: Path) -> dict:
    if not log_path.is_file(): return dict(present=False)
    rows = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    exec_rows = [r for r in rows if r.get("tool") in ("exec_nb", "exec_nbs")]
    manual_py = sum("python" in (r.get("params") or {}) for r in exec_rows)
    repeats, bigrams = Counter(), Counter()
    batch_saved, orient_saved, verify_saved = 0, 0, 0
    for i, row in enumerate(rows):
        if i == 0: continue
        t, prev = row.get("tool", ""), rows[i - 1]
        dt = _parse_ts(row.get("ts", "")) - _parse_ts(prev.get("ts", ""))
        if not (0 <= dt <= 120): continue
        if prev.get("tool") == t:
            repeats[t] += 1
            if t in _BATCH_TOOLS: batch_saved += 1
        else:
            pair = (prev.get("tool", ""), t)
            bigrams[f"{pair[0]}->{pair[1]}"] += 1
            if pair in _VERIFY_PAIRS: verify_saved += 1
            elif pair[0] in _ORIENT_TOOLS and pair[1] in _ORIENT_TOOLS: orient_saved += 1
    return dict(present=True, total_calls=len(rows), exec_calls=len(exec_rows), manual_python_overrides=manual_py,
        back_to_back_repeats=dict(repeats.most_common(10)), top_bigrams=dict(bigrams.most_common(10)),
        simulated_savings=dict(batch=batch_saved, orient=orient_saved, verify=verify_saved,
            total=batch_saved + orient_saved + verify_saved))


def _compare(base: dict, cur: dict) -> str:
    lines = ["## Benchmark Delta", "", "| Repo | Reads/NB (before -> after) | Review ms (before -> after) | Delta | Diag drift | Ambig calls+tests |", "| --- | --- | --- | --- | --- | --- |"]
    b_map = {r["repo"]: r for r in base["repos"]}
    tot_b_ms = tot_c_ms = tot_b_reads = tot_c_reads = 0
    for r in cur["repos"]:
        b = b_map.get(r["repo"])
        if not b: continue
        tot_b_ms, tot_c_ms = tot_b_ms + b["review_ms"], tot_c_ms + r["review_ms"]
        tot_b_reads, tot_c_reads = tot_b_reads + b["read_nb_calls"], tot_c_reads + r["read_nb_calls"]
        pct = round(100 * (r["review_ms"] - b["review_ms"]) / b["review_ms"], 1) if b["review_ms"] else 0.0
        added = {k: r["diag_by_code"][k] - b["diag_by_code"].get(k, 0) for k in r["diag_by_code"] if r["diag_by_code"][k] != b["diag_by_code"].get(k, 0)}
        removed = {k: -b["diag_by_code"][k] for k in b["diag_by_code"] if k not in r["diag_by_code"]}
        drift = {**added, **removed}
        drift_s = "0" if not drift else ", ".join(f"{k}:{v:+d}" for k, v in sorted(drift.items()))
        b_amb = b["graph"]["calls_ambiguous"] + b["graph"]["tests_ambiguous"]
        c_amb = r["graph"]["calls_ambiguous"] + r["graph"]["tests_ambiguous"]
        lines.append(f"| `{r['repo']}` | {b['reads_per_nb']} -> {r['reads_per_nb']} | {b['review_ms']} -> {r['review_ms']} | {pct:+.1f}% | {drift_s} | {b_amb} -> {c_amb} |")
    tot_pct = round(100 * (tot_c_ms - tot_b_ms) / tot_b_ms, 1) if tot_b_ms else 0.0
    lines.append(f"| **Total** | {tot_b_reads} -> {tot_c_reads} reads | {tot_b_ms} -> {tot_c_ms} ms | **{tot_pct:+.1f}%** | — | — |")
    lines.append("")
    lines.append(f"Probes: worktree `.venv` `{base['probes']['worktree_venv_resolved']} -> {cur['probes']['worktree_venv_resolved']}`, `tst_flags` `{base['probes']['tst_flags_skipped']} -> {cur['probes']['tst_flags_skipped']}`")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Benchmark nbskill across ease-ws repos.")
    ap.add_argument("--ws-root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--repos", nargs="*", default=list(DEFAULT_REPOS))
    ap.add_argument("--out", type=Path, default=None, help="Write JSON snapshot to this path.")
    ap.add_argument("--compare", type=Path, default=None, help="Compare against a baseline JSON snapshot.")
    ap.add_argument("--usage-log", type=Path, default=Path.home() / ".nbskill-usage.jsonl")
    args = ap.parse_args()

    repos_res = [_eval_repo(args.ws_root / name) for name in args.repos if (args.ws_root / name).is_dir()]
    snap = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), repos=repos_res,
        probes=_eval_probes(), usage=_eval_usage_log(args.usage_log))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.compare and args.compare.is_file(): print(_compare(json.loads(args.compare.read_text(encoding="utf-8")), snap))
    else:
        for r in repos_res:
            g = r["graph"]
            print(f"{r['repo']:24s} nbs={r['nb_count']:2d} reads={r['read_nb_calls']:3d} ({r['reads_per_nb']:.1f}x) ms={r['review_ms']:5d} diags={r['diag_total']:3d} ambig={g['calls_ambiguous']}+{g['tests_ambiguous']}")
        print("probes:", snap["probes"])
        print("usage:", snap["usage"].get("simulated_savings"), "manual_py:", snap["usage"].get("manual_python_overrides"))


if __name__ == "__main__": main()
