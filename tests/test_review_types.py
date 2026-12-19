import os, subprocess
import pytest
from fastcore.nbio import mk_cell, new_nb, read_nb, write_nb
import codeskill.typecheck as types
from nbskill.review import review_nb


def test_type_review_scope_and_changed_cells(tmp_path, monkeypatch):
    (tmp_path / 'pyproject.toml').write_text('[project]\nname = "review-demo"\nversion = "0.1.0"\n\n[tool.nbskill]\nskip_paths = ["skip.ipynb"]\n')
    path = tmp_path / 'demo.ipynb'
    write_nb(new_nb([mk_cell('# Demo', 'markdown'), mk_cell('## Values', 'markdown'),
        mk_cell('def old() -> int:\n    return "old"', id='old'),
        mk_cell('def changed() -> int:\n    return "changed"', id='changed')]), path)
    write_nb(new_nb([mk_cell('def skipped() -> int:\n    return "skip"')]), tmp_path / 'skip.ipynb')
    (tmp_path / 'outside.py').write_text('def outside() -> int:\n    return "outside"\n')
    env = {**os.environ, 'GIT_AUTHOR_NAME': 'Test', 'GIT_COMMITTER_NAME': 'Test',
        'GIT_AUTHOR_EMAIL': 'test@example.com', 'GIT_COMMITTER_EMAIL': 'test@example.com'}
    for args in [('init', '-b', 'main'), ('add', '.'), ('commit', '-m', 'baseline')]:
        subprocess.run(['git', *args], cwd=tmp_path, env=env, check=True, capture_output=True)
    calls, check = [], types.type_check

    def recorded(*args, **kwargs):
        calls.append((args, kwargs))
        return check(*args, **kwargs)

    monkeypatch.setattr(types, 'type_check', recorded)
    plain = review_nb(tmp_path, include_style=False, include_arch=False)
    assert not calls and not any(d.source == 'codeskill' for d in plain)
    full = review_nb(tmp_path, include_style=False, include_arch=False, include_types=True)
    findings = [d for d in full if d.source == 'codeskill']
    assert len(calls) == 1 and calls[0][1]['since'] is None
    assert {d.cell_id for d in findings} == {'old', 'changed'}
    assert full.counts['type'] == 2 and not full.ok
    assert all(d.path == 'demo.ipynb' and d.chapter == 'Values' and d.lnhash.startswith('2|') for d in findings)
    clean = review_nb(tmp_path, include_style=False, include_arch=False, include_types=True, since='HEAD')
    assert clean.counts['type'] == 0
    assert {d.cell_id for d in clean.suppressed if d.source == 'codeskill'} == {'old', 'changed'}
    nb = read_nb(path)
    nb.cells[-1].source += '\nmarker = 1'
    nb.cells[-2].outputs = [dict(output_type='stream', name='stdout', text='saved output')]
    nb.cells[-2].metadata['nbskill'] = dict(executed_hash='saved')
    write_nb(nb, path)
    write_nb(new_nb([mk_cell('def fresh() -> int:\n    return "fresh"', id='fresh')]), tmp_path / 'fresh.ipynb')
    edited = review_nb(tmp_path, include_style=False, include_arch=False, include_types=True, since='main')
    assert {d.cell_id for d in edited if d.source == 'codeskill'} == {'changed', 'fresh'}
    assert {d.cell_id for d in edited.suppressed if d.source == 'codeskill'} == {'old'}
    single = review_nb(path, include_style=False, include_arch=False, include_types=True, since='HEAD')
    assert {d.cell_id for d in single if d.source == 'codeskill'} == {'changed'}
    with pytest.raises(RuntimeError, match=findings[0].code):
        review_nb(path, include_style=False, include_arch=False, include_types=True, since='HEAD', strict=True)
    with pytest.raises(RuntimeError, match='missing-review-ref'):
        review_nb(path, include_style=False, include_arch=False, include_types=True, since='missing-review-ref')
    config = tmp_path / 'pyproject.toml'
    config.write_text(config.read_text() + f'ignore = ["{findings[0].code}"]\n')
    ignored = review_nb(path, include_style=False, include_arch=False, include_types=True)
    assert ignored.counts['type'] == 0
