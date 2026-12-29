"""Check central discovery and component selection delegate to external owners."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from owner_fixtures import init_owner

root=Path(__file__).resolve().parents[1]
rows=json.loads((root/'repositories.json').read_text())
seo=next(row for row in rows if row['name']=='repo_seo_optimization')
assert seo['kind']=='metadata' and seo.get('dependency_only') and 'installer' not in seo, seo
with tempfile.TemporaryDirectory() as directory:
    temp=Path(directory)
    projects=temp/'projects'
    projects.mkdir()
    for row in rows:
        if row.get('kind') == 'metadata':
            continue
        checkout=projects/row['name']
        init_owner(checkout, row['source'])
        (checkout/'install.sh').write_text("""#!/bin/sh
case "$1" in
  --list-components)
    if [ "${HUB_DUPLICATE_METADATA:-}" = 1 ]; then
      printf 'skills\tNative skills\ton\nskills\tConflicting duplicate\toff\n'
    else
      printf 'skills\tNative skills\ton\n'
    fi ;;
  --detect)
    if [ "${HUB_DUPLICATE_STATE:-}" = 1 ]; then
      printf 'skills\tinstalled\nskills\tabsent\n'
    fi ;;
  *) printf "%s\n" "$*" >> "$HUB_CALLS" ;;
esac
""")
    env=dict(os.environ,HUB_CALLS=str(temp/'calls'))
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--list-components','linux_taskbar_window_count'],env=env,text=True,capture_output=True)
    assert result.returncode==0 and 'skills\tNative skills' in result.stdout,result.stderr
    assert not (temp/'calls').exists()
    duplicate_metadata = subprocess.run(
        ['bash', str(root/'install.sh'), '--projects-dir', str(projects), '--list-components', 'linux_taskbar_window_count'],
        env=dict(env, HUB_DUPLICATE_METADATA='1'), text=True, capture_output=True,
    )
    assert duplicate_metadata.returncode != 0 and 'duplicate' in duplicate_metadata.stderr.lower(), duplicate_metadata.stderr
    duplicate_state = subprocess.run(
        ['bash', str(root/'install.sh'), '--projects-dir', str(projects), '--detect'],
        env=dict(env, HUB_DUPLICATE_STATE='1'), text=True, capture_output=True,
    )
    assert duplicate_state.returncode != 0 and 'duplicate detection metadata' in duplicate_state.stderr, duplicate_state.stderr
    assert not (temp/'calls').exists()
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--list'],env=env,text=True,capture_output=True)
    assert result.returncode==0 and 'repo_seo_optimization' not in result.stdout,result.stderr
    assert not (projects/'repo_seo_optimization').exists()
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','linux_taskbar_window_count','--components','skills'],env=env,text=True,capture_output=True)
    assert result.returncode==0,result.stderr
    assert (temp/'calls').read_text()=='--select skills\n'
    component_errors = [
        ('unknown', 'select one or more known component IDs; use --list-components OWNER'),
        ('skills,skills', 'duplicate component selection'),
    ]
    rejected = [
        ([action, 'codex', '--components', ids], diagnostic)
        for action in ('--select', '--reconfigure', '--uninstall')
        for ids, diagnostic in component_errors
    ]
    rejected.extend([
        (['--select', 'linux_taskbar_window_count,codex', '--components', 'skills'],
         'unqualified --components requires exactly one selected repository'),
        (['--select', 'unknown'], 'select one or more known repository names; use --list'),
        (['--select', 'codex,codex'], 'duplicate repository selection'),
    ])
    for args, diagnostic in rejected:
        result = subprocess.run(['bash', str(root/'install.sh'), '--projects-dir', str(projects), *args],
                                env=env, text=True, capture_output=True)
        assert result.returncode == 2 and not result.stdout, (args, result.stdout, result.stderr)
        if diagnostic == 'duplicate component selection':
            assert diagnostic in result.stderr, (args, result.stderr)
        else:
            assert result.stderr.splitlines() == [diagnostic], (args, result.stderr)
        assert (temp/'calls').read_text() == '--select skills\n', (args, (temp/'calls').read_text())
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--configure','codex','--dry-run'],env=env,text=True,capture_output=True)
    assert result.returncode==0 and str(projects/'codex/install.sh') in result.stdout,result.stderr
    assert (temp/'calls').read_text()=='--select skills\n'
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','codex','--components',''],env=env,text=True,capture_output=True)
    assert result.returncode==0 and (temp/'calls').read_text()=='--select skills\n--select \n',(result.stdout,result.stderr)
print('PASS: central component discovery, exact owner selection, rejected-state preservation and owner menu preview')

with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)
    owner = 'linux_taskbar_window_count'
    checkout = projects/owner
    init_owner(checkout, next(row['source'] for row in rows if row['name'] == owner))
    (checkout/'install.sh').write_text(r'''
echo "$1 $MT_STACK_VERBOSE" >> "$HUB_CALLS"
if [[ $1 == --list-components ]]; then
    printf 'skills\tNative skills\ton\n'
else
    echo 'owner warning' >&2
    [[ $MT_STACK_VERBOSE != 1 ]] || echo 'owner details' >&2
fi
''')
    for mode, value in (([], '0'), (['--verbose'], '1')):
        calls = projects/'calls'
        calls.write_text('')
        result = subprocess.run(['bash', str(root/'install.sh'), '--projects-dir', str(projects),
                                 '--offline', '--select', owner, '--components', 'skills', *mode],
                                env=dict(os.environ, HUB_CALLS=str(calls), MT_STACK_VERBOSE='stale'),
                                capture_output=True, text=True, timeout=10)
        assert result.returncode == 0 and 'owner warning' in result.stderr, result.stderr
        assert ('owner details' in result.stderr) == bool(mode), mode
        assert calls.read_text().splitlines() == [f'--list-components {value}', f'--select {value}'], calls.read_text()
print('PASS: owner metadata and actions inherit the selected diagnostic mode')

# Use the public dispatcher with a shorter deadline for this isolated fixture.
import contextlib
import io
import sys
from unittest.mock import patch

sys.path.insert(0, str(root))
import stack

with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)
    owner = 'linux_taskbar_window_count'
    checkout = projects/owner
    init_owner(checkout, next(row['source'] for row in rows if row['name'] == owner))
    (checkout/'install.sh').write_text('sleep 1\nprintf "skills\\tNative skills\\ton\\n"\n')
    output, errors = io.StringIO(), io.StringIO()
    with patch('hub.owners.QUERY_TIMEOUT', 0.1, create=True), contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        status = stack.main(['--projects-dir', str(projects), '--offline', '--list-components', owner])
    assert status == 2 and not output.getvalue(), (status, output.getvalue())
    assert all(term in errors.getvalue() for term in (owner, '--list-components', 'timed out')), errors.getvalue()
print('PASS: a stalled owner query fails with its owner and operation')

from threading import Barrier, Event


def synchronized_query(checkout, row, flag, optional=False):
    """Require two independent owner reads to overlap and finish in reverse order.
    Parameters: checkout - fixture path; row - registry owner; flag - protocol request; optional - optional query marker.
    Returns: component or installed-state text for the selected fixture.
    """
    print(f'checkout={checkout} row={row} flag={flag} optional={optional}', file=sys.__stderr__)
    if flag == '--list-components':
        barrier.wait(timeout=3)
        if row['name'] == names[0]:
            assert peer_completed.wait(timeout=3)
            if failure:
                raise failure
        else:
            peer_completed.set()
        result = 'sample\tSample\ton\n'
    else:
        assert flag == '--detect', flag
        result = 'sample\tinstalled\n'
    print(result, file=sys.__stderr__)
    return result


with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)
    names = ['linux_taskbar_window_count', 'linux_taskbar_monitor']
    for name in names:
        init_owner(projects/name, next(row['source'] for row in rows if row['name'] == name))
        (projects/name/'install.sh').touch()
    for failure in (None, ValueError('fixture failure'), KeyboardInterrupt()):
        barrier, peer_completed = Barrier(2), Event()
        output, errors = io.StringIO(), io.StringIO()
        with patch('hub.owners.query_owner', synchronized_query), contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            try:
                status = stack.main(['--projects-dir', str(projects), '--dry-run', '--detect'])
            except KeyboardInterrupt:
                assert isinstance(failure, KeyboardInterrupt) and not output.getvalue()
                continue
        if failure:
            assert status == 2 and not output.getvalue(), (failure, status)
            assert names[0] in errors.getvalue() and 'fixture failure' in errors.getvalue(), errors.getvalue()
        else:
            assert status == 0 and output.getvalue().splitlines() == [f'{name}\tsample\tinstalled' for name in names], errors.getvalue()
print('PASS: aggregate reads overlap, preserve order, identify failures and propagate cancellation')

import fcntl

# A command can fit its own timeout and still exceed the aggregate budget.
with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)
    owner = 'linux_taskbar_window_count'
    checkout = projects/owner
    init_owner(checkout, next(row['source'] for row in rows if row['name'] == owner))
    (checkout/'install.sh').write_text(r'''
if [[ $1 == --list-components ]]; then
    printf 'sample\tSample\ton\n'
else
    (exec 9>running; flock 9; sleep 1; touch escaped) &
    wait
    printf 'sample\tinstalled\n'
fi
''')
    output, errors = io.StringIO(), io.StringIO()
    with patch('hub.discovery.DISCOVERY_TIMEOUT', 0.3, create=True), contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        status = stack.main(['--projects-dir', str(projects), '--dry-run', '--detect'])
    assert status == 2 and not output.getvalue(), (status, output.getvalue())
    assert owner in errors.getvalue() and 'deadline' in errors.getvalue(), errors.getvalue()
    assert not (checkout/'escaped').exists()
    with (checkout/'running').open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
print('PASS: aggregate discovery stops running owner groups at its deadline')
