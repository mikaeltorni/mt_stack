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
        (checkout/'install.sh').write_text('#!/bin/sh\ncase "$1" in --list-components) printf "skills\\tNative skills\\ton\\n";; *) printf "%s\\n" "$*" >> "$HUB_CALLS";; esac\n')
    env=dict(os.environ,HUB_CALLS=str(temp/'calls'))
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--list-components','linux_taskbar_window_count'],env=env,text=True,capture_output=True)
    assert result.returncode==0 and 'skills\tNative skills' in result.stdout,result.stderr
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
        assert result.stderr.splitlines() == [diagnostic], (args, result.stderr)
        assert (temp/'calls').read_text() == '--select skills\n', (args, (temp/'calls').read_text())
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--configure','codex','--dry-run'],env=env,text=True,capture_output=True)
    assert result.returncode==0 and str(projects/'codex/install.sh') in result.stdout,result.stderr
    assert (temp/'calls').read_text()=='--select skills\n'
    result=subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','codex','--components',''],env=env,text=True,capture_output=True)
    assert result.returncode==0 and (temp/'calls').read_text()=='--select skills\n--select \n',(result.stdout,result.stderr)
print('PASS: central component discovery, exact owner selection, rejected-state preservation and owner menu preview')
