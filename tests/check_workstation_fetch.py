"""Verify explicit workstation fetch uses Git authentication and reuses checkouts."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from owner_fixtures import DETECT_CATALOG, ACC_INSTALL

root = Path(__file__).resolve().parents[1]
owner = 'linux_configuration_setup'
with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    seed = sandbox / 'seed'
    remotes = sandbox / 'remotes'
    remotes.mkdir()
    projects = sandbox / 'workstation'
    subprocess.run(['git', 'init', '-qb', 'owner-default', str(seed)], check=True)
    (seed / 'install.sh').write_text(
        '#!/bin/sh\ncase "$1" in\n'
        '--list-components) printf "%s\\t%s\\ton\\n" '
        'clock_calendar Clock hide_notification_banners Notifications new_window_focus Focus dark_mode Theme favorites Favorites terminal_theme Terminal kitty_defaults Kitty '
        'tmux_defaults Tmux dash_to_panel Dash-to-Panel;;\n--detect)' + DETECT_CATALOG + ';;\nesac\n'
    )
    subprocess.run(['git', '-C', str(seed), 'add', 'install.sh'], check=True)
    subprocess.run(['git', '-C', str(seed), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'owner fixture'], check=True)
    subprocess.run(['git', 'clone', '--bare', '-q', str(seed), str(remotes / f'{owner}.git')], check=True)
    config = sandbox / 'gitconfig'
    subprocess.run(['git', 'config', '--file', str(config), f'url.{remotes.as_uri()}/.insteadOf', 'https://github.com/mikaeltorni/'], check=True)
    environment = dict(os.environ, GIT_CONFIG_GLOBAL=str(config))
    command = ['bash', str(root / 'install.sh'), '--projects-dir', str(projects), '--list-components', owner]
    for flags in (['--workstation'], ['--fetch'], ['--workstation', '--fetch', '--offline']):
        rejected = subprocess.run(command + flags, env=environment, capture_output=True, text=True, timeout=10)
        assert rejected.returncode == 2 and not projects.exists(), (flags, rejected.stderr)
    preview = subprocess.run(command + ['--workstation', '--fetch', '--dry-run'], env=environment, capture_output=True, text=True, timeout=10)
    assert preview.returncode == 0 and not projects.exists(), preview.stderr
    assert 'git clone' in preview.stdout and 'credential.helper=' not in preview.stdout, preview.stdout
    query = ['bash', str(root / 'install.sh'), '--projects-dir', str(projects), '--dry-run']
    for profile in ([], ['--workstation', '--fetch']):
        for flag in ('--export-selection', '--detect'):
            result = subprocess.run(query + profile + [flag], env=environment, capture_output=True, text=True, timeout=10)
            assert result.returncode == 0 and not projects.exists(), (profile, flag, result.stderr)
            assert len(result.stderr.splitlines()) == 1 and 'unavailable checkouts' in result.stderr, result.stderr
            detailed = subprocess.run(query + profile + [flag, '--verbose'], env=environment,
                                      capture_output=True, text=True, timeout=10)
            assert detailed.returncode == 0 and detailed.stdout == result.stdout, detailed.stderr
            assert ' clone --single-branch ' in detailed.stderr, detailed.stderr
            assert ' clone --single-branch ' not in result.stdout, result.stdout
            if flag == '--export-selection':
                assert json.loads(result.stdout) == {'schema_version': 1, 'scope': 'master', 'repos': {}}
            else:
                assert not result.stdout.strip(), result.stdout
    rejected = subprocess.run(query + ['--workstation', '--offline', '--export-selection'], env=environment, capture_output=True, text=True, timeout=10)
    assert rejected.returncode == 2 and not projects.exists(), rejected.stderr
    fetched = subprocess.run(command + ['--workstation', '--fetch'], env=environment, capture_output=True, text=True, timeout=10)
    assert fetched.returncode == 0 and fetched.stdout.startswith('clock_calendar\tClock\ton\n'), (fetched.stdout, fetched.stderr)
    checkout = projects / owner
    branch = subprocess.check_output(['git', '-C', str(checkout), 'branch', '--show-current'], text=True).strip()
    assert branch == 'owner-default', branch
    reused = subprocess.run(command + ['--workstation', '--offline'], env=environment, capture_output=True, text=True, timeout=10)
    assert reused.returncode == 0 and reused.stdout.startswith('clock_calendar\t'), reused.stderr
    preview_catalog = subprocess.run(query + ['--workstation', '--fetch', '--export-selection'], env=environment, capture_output=True, text=True, timeout=10)
    assert preview_catalog.returncode == 0, preview_catalog.stderr
    expected_components = ('clock_calendar', 'hide_notification_banners', 'new_window_focus', 'dark_mode', 'favorites', 'terminal_theme', 'kitty_defaults', 'tmux_defaults', 'dash_to_panel')
    assert json.loads(preview_catalog.stdout)['repos'] == {
        owner: {'enabled': 1, 'components': {name: {'on': 1, 'uninstall': 0} for name in expected_components}}
    }, preview_catalog.stdout
    preview_status = subprocess.run(query + ['--workstation', '--fetch', '--detect'], env=environment, capture_output=True, text=True, timeout=10)
    assert preview_status.returncode == 0, preview_status.stderr
    assert preview_status.stdout.splitlines() == [f'{owner}\t{name}\tabsent' for name in expected_components], preview_status.stdout
    assert sorted(projects.iterdir()) == [checkout], list(projects.iterdir())
print('PASS: explicit fresh workstation clone, inherited Git authentication, default branch and offline reuse')

with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    projects = sandbox / 'workstation'
    remotes = sandbox / 'remotes'
    remotes.mkdir()
    calls = sandbox / 'calls'
    owners = ('linux_agent_command_center', 'linux_keyboard_workflows')
    inputs = ('linux_codex_claude_code_setup', 'linux_window_selection_indicator', 'linux_codex_token_counter_dep', 'programming_prompts')
    for owner in (*owners, *inputs):
        seed = sandbox / owner
        subprocess.run(['git', 'init', '-qb', 'owner-default', str(seed)], check=True)
        (seed / 'install.sh').write_text('''#!/bin/sh
set -eu
case "$1" in
  --list-components) printf 'optional\\tOptional\\ton\\n' ;;
  --default) ''' + ACC_INSTALL + '''printf '%s\n' "${PWD##*/}" >> "$HUB_CALLS" ;;
  *) exit 91 ;;
esac
''')
        if owner == 'linux_codex_token_counter_dep':
            (seed / 'install.sh').write_text(r"""#!/bin/sh
set -eu
case "$1" in
  --list-components) printf 'token_counter\tCounter\ton\n' ;;
  --detect) printf 'token_counter\tinstalled\n' ;;
  --select)
    test "$2" = token_counter
    echo counter >> "$HUB_CALLS"
    if test "${HUB_STALE_COUNTER:-}" = yes; then exit 0; fi
    mkdir -p "$HOME/.local/bin"
    counter="$HOME/.local/bin/linux_codex_token_counter.py"
    printf 'def read_rollout(path): ...\ndef commit_activity(projects, now): ...\n' > "$counter"
    chmod +x "$counter" ;;
  *) exit 91 ;;
esac
""")
        if owner == 'programming_prompts':
            (seed / 'scripts').mkdir()
            (seed / 'scripts/global_instructions.py').touch()
        subprocess.run(['git', '-C', str(seed), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(seed), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                        'commit', '-qm', 'owner fixture'], check=True)
        subprocess.run(['git', 'clone', '--bare', '-q', str(seed), str(remotes / f'{owner}.git')], check=True)

    config = sandbox / 'gitconfig'
    subprocess.run(['git', 'config', '--file', str(config), f'url.{remotes.as_uri()}/.insteadOf',
                    'https://github.com/mikaeltorni/'], check=True)
    bin_dir = sandbox / 'bin'
    bin_dir.mkdir()
    for tool, version in (('node', 'v22.1.0'), ('npm', '10.0.0')):
        executable = bin_dir / tool
        executable.write_text(f'#!/bin/sh\nprintf "{version}\\n"\n')
        executable.chmod(0o755)
    environment = dict(os.environ, GIT_CONFIG_GLOBAL=str(config), HUB_CALLS=str(calls),
                       HOME=str(sandbox / 'home'), PATH=str(bin_dir) + os.pathsep + os.environ['PATH'])
    command = ['bash', str(root / 'install.sh'), '--workstation', '--fetch', '--select']
    for variable in ('CODEX_CLAUDE_SETUP_DIR', 'WINDOW_SELECTION_INDICATOR_DIR', 'CODEX_TOKEN_COUNTER_DIR', 'PROGRAMMING_PROMPTS_DIR'):
        environment.pop(variable, None)
    for selection, expected in ((owners[0], owners[:1]), (owners[1], owners)):
        (sandbox / 'home/.local/bin/worktree_behind.py').unlink(missing_ok=True)
        counter = sandbox / 'home/.local/bin/linux_codex_token_counter.py'
        counter.parent.mkdir(parents=True, exist_ok=True)
        counter.write_text('def read_rollout(path): ...\n')
        counter.chmod(0o755)
        target = projects / selection
        selected = command + [selection, '--projects-dir', str(target)]
        preview = subprocess.run(selected + ['--dry-run'], env=environment, capture_output=True, text=True, timeout=10)
        assert preview.returncode == 0 and not target.exists(), preview.stderr
        assert 'credential.helper=' not in preview.stdout, preview.stdout
        installed = subprocess.run(selected, env=environment, capture_output=True, text=True, timeout=10)
        assert installed.returncode == 0, installed.stderr
        assert calls.read_text().splitlines() == ['counter', *expected], calls.read_text()
        assert {checkout.name for checkout in target.iterdir()} == set((*expected, *inputs))
        calls.unlink()
        counter.chmod(0o644)
        (sandbox / "home/.local/bin/worktree_behind.py").unlink(missing_ok=True)
        failed = subprocess.run(selected, env=dict(environment, HUB_STALE_COUNTER='yes'),
                                capture_output=True, text=True, timeout=10)
        assert failed.returncode == 2 and 'required components still absent: token_counter' in failed.stderr, failed.stderr
        assert calls.read_text().splitlines() == ['counter'], calls.read_text()
        calls.unlink()
        counter.chmod(0o755)
        (target / 'linux_codex_token_counter_dep').rename(sandbox / (selection + '-saved'))
        (sandbox / 'home/.local/bin/worktree_behind.py').unlink(missing_ok=True)
        repeated = subprocess.run([*command[:3], '--offline', *selected[4:]], env=environment,
                                  capture_output=True, text=True, timeout=10)
        assert repeated.returncode == 0, repeated.stderr
        assert calls.read_text().splitlines() == list(expected), calls.read_text()
        calls.unlink()
print('PASS: fresh workstation fetch installs ACC alone or before Linux Keyboard Workflows')
