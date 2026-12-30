"""Check uniform hub lifecycle commands using isolated public owner fixtures."""
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import tempfile

from owner_fixtures import ACC_INSTALL, init_owner, install_counter

ROOT = Path(__file__).resolve().parents[1]
rows = [row for row in json.loads((ROOT/'repositories.json').read_text())
        if not row.get('dependency_only')]
extra_components = {}
for row in rows:
    for requirements in (row.get('setup_requires', ()), *row.get('requires', {}).values()):
        for owner, component in requirements:
            extra_components.setdefault(owner, set()).add(component)
with tempfile.TemporaryDirectory(prefix='hub lifecycle ') as directory:
    temporary = Path(directory)
    projects = temporary/'projects'
    projects.mkdir()
    calls = temporary/'calls'
    sudo_calls = temporary/'sudo-calls'
    bin_dir = temporary/'bin'
    bin_dir.mkdir()
    sudo = bin_dir/'sudo'
    sudo.write_text('''#!/bin/bash
set -eu
printf '%s\\n' "$*" >> "$HUB_SUDO_CALLS"
while [[ "$1" != -- ]]; do shift; done
shift
command=()
for arg in "$@"; do
  [[ "$arg" != ISC_RECEIPT_DIR=/var/lib/mt-stack/receipts ]] || arg="ISC_RECEIPT_DIR=$XDG_STATE_HOME/isc/receipts"
  command+=("$arg")
done
exec "${command[@]}"
''')
    sudo.chmod(0o755)
    for name, version in (('node', 'v22.1.0'), ('npm', '10.0.0')):
        tool = bin_dir/name
        tool.write_text(f'#!/bin/sh\nprintf "{version}\\n"\n')
        tool.chmod(0o755)
    home = temporary/'home'
    home.mkdir()
    counter = home/'.local/bin/linux_codex_token_counter.py'
    counter.parent.mkdir(parents=True, exist_ok=True)
    install_counter(counter)
    for row in rows:
        checkout = projects/row['name']
        init_owner(checkout, row['source'])
        shutil.copytree(ROOT/'.installer-support', checkout/'.installer-support', ignore=shutil.ignore_patterns('__pycache__', '.log'))
        (checkout/'install.sh').write_text('''#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/.installer-support/bootstrap.sh"
isc_activate_components
ISC_REPO_NAME="${SCRIPT_DIR##*/}"
# Apply an isolated fixture component.
# Parameters: none. Returns: zero.
apply_component() { printf 'parameters=none\\n0\\n' >&2; }
# Reverse an isolated fixture component.
# Parameters: none. Returns: zero.
remove_component() { printf 'parameters=none\\n0\\n' >&2; }
ISC_COMPONENTS=("alpha|Alpha|on|apply_component||remove_component" "beta|Beta|off|apply_component||remove_component")
for default_id in ${HUB_PROFILE_IDS:-}; do
  if [[ "$ISC_REPO_NAME" == linux_codex_claude_code_setup ]]; then
    ISC_COMPONENTS+=("$default_id|Skill|off|apply_component||remove_component")
  fi
done
for id in $(cat "$SCRIPT_DIR/fixture-components"); do
  ISC_COMPONENTS+=("$id|Dependency|off|apply_component||remove_component")
done
case "${1:-}" in
 --select|--select=*|--uninstall|--uninstall=*|--reconfigure|--reconfigure=*|--default|--all)
  ''' + ACC_INSTALL + '''
  printf '%s:%s\\n' "$ISC_REPO_NAME" "$*" >> "$OWNER_CALLS" ;;
esac
component_main "$@"
''')
        (checkout/'fixture-components').write_text(' '.join(sorted(extra_components.get(row['name'], ()))))
        if row['name'] == 'programming_prompts':
            (checkout/'scripts').mkdir()
            (checkout/'scripts/global_instructions.py').touch()
    defaults = ('skill-ssh-vm', 'dispatch-skill-github-seo', 'dispatch-skill-github-portfolio-scan')
    cli_owner = 'linux_codex_claude_code_setup'
    env = dict(PATH=f"{bin_dir}:{os.environ['PATH']}", HOME=str(home), USER=os.environ.get('USER', 'mk'),
               OWNER_CALLS=str(calls), XDG_STATE_HOME=str(temporary/'state'),
               XDG_CACHE_HOME=str(temporary/'cache'), TERM='xterm', HUB_PROFILE_IDS=' '.join(defaults),
               HUB_SUDO_CALLS=str(sudo_calls))
    public = ['bash', str(ROOT/'install.sh'), '--projects-dir', str(projects), '--offline']
    result = subprocess.run([*public, '--detect'], env=env, text=True, capture_output=True)
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert set(result.stdout.splitlines()) == {
        row['name']+'\t'+component+'\tabsent'
        for row in rows for component in (
            'alpha', 'beta', *extra_components.get(row['name'], ()),
            *(defaults if row['name'] == cli_owner else ()),
        )
    }, result.stdout
    assert not calls.exists()
    assert not sudo_calls.exists()
    result = subprocess.run([*public, '--export-selection'], env=env, text=True, capture_output=True)
    assert result.returncode == 0, (result.stdout, result.stderr)
    document = json.loads(result.stdout)
    assert document['scope'] == 'master' and document['schema_version'] == 1, document
    assert set(document['repos']) == {row['name'] for row in rows}, document
    for row in rows:
        record = document['repos'][row['name']]
        assert record['enabled'] == int(row['default']), (row, record)
        selected = {name for name, component in record['components'].items() if component['on']}
        assert selected == (set(defaults) if row['name'] == cli_owner else {'alpha'}), record
    assert not calls.exists()
    # Even a valid component name must not trigger prerequisite setup when absent.
    (bin_dir/'node').write_text('#!/bin/sh\nexit 1\n')
    for owner, ids, reason in (
        ('linux_agent_command_center', '', 'at least one installed component'),
        (cli_owner, 'cline_cli', 'cline_cli'),
        ('linux_keyboard_workflows', 'alpha', 'alpha'),
    ):
        result = subprocess.run([*public, '--reconfigure', owner, '--components', ids],
                                env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 2 and reason in result.stderr, (owner, ids, result)
        assert not calls.exists() and not sudo_calls.exists(), (owner, ids, result.stdout)
    (bin_dir/'node').write_text('#!/bin/sh\necho v22.1.0\n')
    result = subprocess.run([*public, '--all'], env=env, text=True, capture_output=True)
    assert result.returncode == 0, (result.stdout, result.stderr)
    all_calls = {row['name']: '--all' for row in rows}
    all_calls['linux_programming_setup'] = '--select alpha,beta'
    expected = ''.join(f'{owner}:{command}\n' for owner, command in all_calls.items())
    assert calls.read_text() == expected, calls.read_text()
    for arguments, additions in (
        (['--all', '--components', 'codex=alpha'], ''.join(f'{owner}:{command}\n' for owner, command in {**all_calls, 'codex': '--select alpha'}.items())),
        (['--uninstall', 'linux_taskbar_window_count,codex', '--components', 'linux_taskbar_window_count=alpha', '--components', 'codex=beta'], 'codex:--uninstall beta\nlinux_taskbar_window_count:--uninstall alpha\n'),
        (['--reconfigure', 'codex', '--components', 'alpha'], 'codex:--reconfigure alpha\n'),
        (['--reconfigure', 'codex'], 'codex:--reconfigure alpha\n'),
        (['--reconfigure', 'linux_taskbar_window_count,codex', '--components', 'linux_taskbar_window_count=beta', '--components', 'codex=alpha'], 'codex:--reconfigure alpha\nlinux_taskbar_window_count:--reconfigure beta\n'),
        (['--uninstall', 'linux_taskbar_window_count'], 'linux_taskbar_window_count:--uninstall beta\n'),
        (['--uninstall', 'linux_taskbar_window_count'], ''),
        (['--uninstall', 'codex', '--components', ''], 'codex:--uninstall \n'),
    ):
        result = subprocess.run([*public, *arguments], env=env, text=True, capture_output=True)
        assert result.returncode == 0, (arguments, result.stdout, result.stderr)
        expected += additions
        assert calls.read_text() == expected, (arguments, calls.read_text())
    result = subprocess.run([*public, '--detect'], env=env, text=True, capture_output=True)
    assert result.returncode == 0, (result.stdout, result.stderr)
    states = {tuple(line.split('\t')[:2]): line.split('\t')[2] for line in result.stdout.splitlines()}
    assert states['linux_taskbar_window_count', 'alpha'] == states['linux_taskbar_window_count', 'beta'] == 'absent', states
    assert states['codex', 'alpha'] == 'installed' and states['codex', 'beta'] == 'absent', states
    for arguments in (
        ['--uninstall', 'linux_taskbar_window_count,codex', '--components', 'linux_taskbar_window_count=alpha', '--components', 'codex=unknown'],
        ['--reconfigure', 'codex', '--components', 'alpha,alpha'],
        ['--reconfigure', 'codex', '--components', ''],
        ['--reconfigure', 'codex,linux_taskbar_window_count', '--components', 'codex=alpha',
         '--components', 'linux_taskbar_window_count=beta'],
        ['--uninstall'], ['--reconfigure'], ['--all', '--default'],
        ['--detect', '--components', 'alpha'], ['--export-selection', '--components', 'alpha'],
        ['--uninstall', 'unknown'], ['--reconfigure', 'codex,codex'],
        ['--uninstall', 'codex', '--components', 'alpha,,beta'],
        ['--select', 'codex,'], ['--select', 'codex codex'],
        ['--list-components', ''],
    ):
        result = subprocess.run([*public, *arguments], env=env, text=True, capture_output=True)
        assert result.returncode == 2, (arguments, result.stdout, result.stderr)
        assert calls.read_text() == expected, (arguments, calls.read_text())
    for arguments in (['--uninstall', 'codex', '--components', 'alpha'], ['--reconfigure', 'codex', '--components', 'alpha'], ['--all']):
        result = subprocess.run([*public, *arguments, '--dry-run'], env=env, text=True, capture_output=True)
        assert result.returncode == 0, (arguments, result.stdout, result.stderr)
        assert calls.read_text() == expected, arguments
    # Malformed owner replies must fail as clean protocol errors without mutations.
    installer = projects/'codex/install.sh'
    original = installer.read_text()
    for flag, reply in (
        ('--detect', ''), ('--detect', 'alpha\tinstalled\n'),
        ('--detect', 'unknown\tinstalled\n'), ('--list-components', 'bad component\tInvalid\ton\n'),
    ):
        guard = 'if [[ "${1:-}" == ' + flag + ' ]]; then printf %s ' + shlex.quote(reply) + '; exit 0; fi\n'
        installer.write_text(original.replace('component_main "$@"', guard + 'component_main "$@"'))
        for args in (['--detect'], ['--uninstall', 'codex'], ['--reconfigure', 'codex']):
            result = subprocess.run([*public, *args], env=env, text=True, capture_output=True, timeout=15)
            assert result.returncode == 2 and 'Traceback' not in result.stderr, (flag, args, reply, result.stderr)
            if reply in ('', 'alpha\tinstalled\n'):
                assert 'incomplete detection' in result.stderr and 'beta' in result.stderr, result.stderr
                assert not result.stdout, result.stdout
            assert calls.read_text() == expected, (flag, args)
        installer.write_text(original)
    # The fork supports reclaiming an installation replaced by another installer.
    installer.write_text("""case "$1" in
      --list-components) printf 'codex_cli\\tCodex\\ton\\n' ;;
      --detect) printf 'codex_cli\\tabsent\\n' ;;
      --reconfigure) test "$2" = codex_cli && echo recovered ;;
      *) exit 2 ;;
    esac
    """)
    result = subprocess.run([*public, '--reconfigure', 'codex', '--components', 'codex_cli'],
                            env=env, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and 'recovered' in result.stdout, result
    installer.write_text(original)
    volume = projects/'linux_luks_configuration/install.sh'
    volume.write_text('''#!/bin/bash
set -eu
case "$1" in
  --list-components) printf 'cryptsetup_tools\\tTools\\toff\\nencrypted_volume\\tVolume\\toff\\n' ;;
  --detect)
    printf 'cryptsetup_tools\\tabsent\\n'
    if [[ -n "${LKS_TARGET_DEVICE:-}" && "${ISC_RECEIPT_DIR:-}" == "$XDG_STATE_HOME/isc/receipts" ]]; then
      printf 'encrypted_volume\\tinstalled\\n'
    else printf 'encrypted_volume\\tabsent\\n'; fi ;;
  --default) test -z "${ISC_RECEIPT_DIR:-}" ;;
  --select|--reconfigure|--uninstall)
    test "${ISC_RECEIPT_DIR:-}" = "$XDG_STATE_HOME/isc/receipts" || exit 29
    test "$LKS_TARGET_DEVICE" = /dev/test-fixture
    test "$LKS_CONFIRM_DEVICE" = /dev/test-fixture
    test "$(cat "$LKS_PASSPHRASE_FILE")" = fixture-secret-value ;;
esac
''')
    secret = temporary/'passphrase'
    secret.touch(mode=0o600)
    secret.write_text('fixture-secret-value')
    explicit = dict(env, LKS_TARGET_DEVICE='/dev/test-fixture', LKS_CONFIRM_DEVICE='/dev/test-fixture',
                    LKS_PASSPHRASE_FILE=str(secret))
    before = sudo_calls.read_bytes() if sudo_calls.exists() else b''
    default_volume = subprocess.run([*public, '--select', 'linux_luks_configuration'], env=env, text=True, capture_output=True)
    assert default_volume.returncode == 0, default_volume.stderr
    assert (sudo_calls.read_bytes() if sudo_calls.exists() else b'') == before
    for action in ('--select', '--reconfigure', '--uninstall'):
        result = subprocess.run([*public, action, 'linux_luks_configuration', '--components', 'encrypted_volume'],
                                env=explicit, text=True, capture_output=True)
        assert result.returncode == 0, (action, result.stderr)
        assert 'fixture-secret-value' not in result.stdout + result.stderr
        sudo_command = sudo_calls.read_text().splitlines()[-1]
        assert '--preserve-env=LKS_TARGET_DEVICE,' in sudo_command, sudo_command
        preserved = sudo_command.split('--preserve-env=')[1].split()[0].split(',')
        assert 'LKS_PASSPHRASE_FILE' in preserved and 'LKS_PASSPHRASE' not in preserved, preserved
        assert 'fixture-secret-value' not in sudo_command
    detected = subprocess.run([*public, '--detect'], env=explicit, text=True, capture_output=True)
    assert detected.returncode == 0, detected.stderr
    assert 'linux_luks_configuration\tencrypted_volume\tinstalled' in detected.stdout.splitlines(), detected.stdout
print('PASS: hub detect/export, complete selection, reconfigure/removal, dry-run and rejection preserve owner state')

with tempfile.TemporaryDirectory(prefix='hub removal ') as directory:
    projects = Path(directory)
    owner = 'linux_agent_command_center'
    calls = projects/'calls'
    for name in ('codex', owner):
        checkout = projects/name
        init_owner(checkout, next(row['source'] for row in rows if row['name'] == name))
        (checkout/'install.sh').write_text("""#!/bin/bash
case "$1" in
  --list-components) printf 'nvidia_notify_hook\\tHook\\ton\\n' ;;
  --detect) printf 'nvidia_notify_hook\\tinstalled\\n' ;;
  --uninstall) printf '%s:%s\\n' "${PWD##*/}" "${ACC_PURGE_NVIDIA_DATA:-0}" >> "$OWNER_CALLS" ;;
  *) exit 1 ;;
esac
""")
    public = ['bash', str(ROOT/'install.sh'), '--projects-dir', str(projects), '--offline',
              '--uninstall', 'codex,' + owner]
    bin_dir = projects/'bin'
    bin_dir.mkdir()
    getent = bin_dir/'getent'
    getent.write_text("""#!/bin/bash
[[ "$1" != -- ]] || shift
[[ "$1" == passwd && "$2" == fixture ]] || exit 2
printf 'fixture:x:1000:1000::%s:/bin/bash\\n' "$FIXTURE_HOME"
""")
    getent.chmod(0o755)
    env = dict(PATH=f'{bin_dir}:{os.environ["PATH"]}', HOME=str(projects/'unrelated-home'), USER='fixture',
               OWNER_CALLS=str(calls), FIXTURE_HOME=directory)
    data = projects/'.codex-nvidia'
    data.mkdir()
    (data/'keep').write_text('session')
    (projects/'.local/codex-nvidia').mkdir(parents=True)
    (projects/'custom').mkdir()
    for label, preview, purge, supported, status, overrides, expected in (
        ('legacy preview', True, '1', False, 0, {}, 'checkout lacks verified NVIDIA data protection'),
        ('legacy live', False, '1', False, 2, {}, 'checkout lacks verified NVIDIA data protection'),
        ('default purge', True, '1', True, 0, {}, 'purge permitted at preview time'),
        ('sudo target', True, '1', True, 0, {'USER': 'wrong-user', 'SUDO_USER': 'fixture'}, 'purge permitted at preview time'),
        ('unknown target', True, '1', True, 0, {'USER': 'wrong-user'}, 'eligibility could not be verified'),
        ('default retain', True, '0', True, 0, {}, 'keep NVIDIA data'),
        ('custom home', True, '1', True, 0, {'NVIDIA_CODEX_HOME': str(projects/'custom')}, 'outside the default directories'),
        ('custom prefix', True, '1', True, 0, {'NVIDIA_CODEX_NPM_PREFIX': str(projects/'custom')}, 'outside the default directories'),
        ('symlink', True, '1', True, 0, {}, 'non-directory or symlink'),
        ('symlink parent', True, '1', True, 0, {}, 'non-directory or symlink'),
        ('live retain', False, '0', True, 0, {}, 'keep NVIDIA data'),
        ('live request', False, '1', True, 0, {}, 'NVIDIA purge requested'),
    ):
        marker = projects/owner/'installer/nvidia-removal-v1'
        if supported:
            marker.parent.mkdir(exist_ok=True)
            marker.write_text('preserve-by-default\n')
        else:
            marker.unlink(missing_ok=True)
        calls.unlink(missing_ok=True)
        args = public + (['--dry-run'] if preview else [])
        link_path = {
            'symlink': projects/'.local/codex-nvidia',
            'symlink parent': projects/'.local',
        }.get(label)
        if link_path:
            saved = link_path.with_name(link_path.name + '-saved')
            link_path.rename(saved)
            link_path.symlink_to(projects/'custom', target_is_directory=True)
        result = subprocess.run(args, env=dict(env, ACC_PURGE_NVIDIA_DATA=purge, **overrides),
                                capture_output=True, text=True, timeout=30)
        if link_path:
            link_path.unlink()
            saved.rename(link_path)
        assert result.returncode == status, (label, result.stderr)
        assert expected in result.stderr, (label, result.stderr)
        permitted = label in ('default purge', 'sudo target')
        assert ('purge permitted at preview time' in result.stderr) == permitted, (label, result.stderr)
        if permitted:
            assert all(str(path) in result.stderr for path in (data, projects/'.local/codex-nvidia')), result.stderr
        assert (data/'keep').read_text() == 'session'
        if status or preview:
            assert not calls.exists(), (args, result.stderr)
        else:
            assert calls.read_text().splitlines() == ['codex:' + purge, owner + ':' + purge]
print('PASS: NVIDIA data removal preview, preservation, purge and legacy checkout refusal')
