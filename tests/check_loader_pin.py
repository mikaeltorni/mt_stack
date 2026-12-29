"""Verify the vendored framework pin and manifest sha256 verification."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import shutil

root = Path(__file__).resolve().parents[1]
support = root / '.installer-support'
manifest = json.loads((support / 'manifest.json').read_text())
for name, expected in manifest['files'].items():
    assert hashlib.sha256((support / name).read_bytes()).hexdigest() == expected, name
PIN = '33d7d1306ec15a46ac11523c540008efc132af08'
base = f'https://raw.githubusercontent.com/mikaeltorni/linux_installation_scripts_functions/{PIN}'
with tempfile.TemporaryDirectory() as directory:
    home = Path(directory)
    isolated = home / 'framework'
    shutil.copytree(support, isolated, ignore=shutil.ignore_patterns('component_menu*.sh'))
    curl = home / 'curl'
    curl.write_text(r'''#!/bin/bash
set -eu
printf '%s\n' "$2" >> "$HOME/requests"
[[ "$2" == "$BASE/"* ]]
name=${2##*/}
[[ "$name" != manifest.json ]] || exit 22
cp "$SUPPORT/$name" "$4"
if [[ "$name" == "$TAMPER" ]]; then
    printf '\ntouch "$HOME/sourced"\n' >> "$4"
fi
''')
    curl.chmod(0o755)
    env = dict(HOME=directory, PATH=f'{directory}:/usr/bin:/bin', BASE=base, SUPPORT=str(support))
    actions = {
        'loader': 'source ./component_loader.sh && isc_component_lib_dir',
        'menu': 'source ./component_runtime.sh && _isc_load_menu && declare -F cm_single_submenu',
    }
    for action, command in actions.items():
        for case in ('valid', 'altered', 'missing entry', 'missing manifest'):
            tamper = 'component_menu_state.sh' if case == 'altered' else ''
            local_manifest = isolated / 'manifest.json'
            if case == 'missing manifest':
                local_manifest.unlink(missing_ok=True)
            elif case == 'missing entry':
                local_manifest.write_text('{"files": {}}')
            else:
                shutil.copyfile(support / 'manifest.json', local_manifest)
            requests = home / 'requests'
            requests.write_text('')
            result = subprocess.run(
                ['bash', '-c', command], cwd=isolated, capture_output=True, text=True,
                env=dict(env, TAMPER=tamper, XDG_CACHE_HOME=str(home / action / case)),
                timeout=20,
            )
            urls = requests.read_text().splitlines()
            assert urls and all(url.startswith(base + '/') for url in urls), (action, case, urls)
            if case in ('valid', 'altered'):
                assert f'{base}/component_menu_state.sh' in urls, (action, case, urls)
            assert not (home / 'sourced').exists(), (action, case)
            assert (result.returncode == 0) == (case == 'valid'), (action, case, result)
print('PASS: immutable framework and menu downloads reject tampering and missing integrity data')
