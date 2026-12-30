"""Regress the hub's external public checkout boundary through its CLI."""
import json
import os
import pty
from pathlib import Path
import subprocess
import tempfile

from owner_fixtures import DETECT_CATALOG, init_owner

root = Path(__file__).resolve().parents[1]
assert not (root/'repositories').exists(), 'hub must not embed project copies'
rows = json.loads((root/'repositories.json').read_text())
assert all(row['visibility']=='public' for row in rows)
with tempfile.TemporaryDirectory() as directory:
    temporary = Path(directory)
    projects = temporary/'projects with spaces'
    projects.mkdir()
    for row in rows:
        checkout = projects/row['name']
        checkout.mkdir()
        init_owner(checkout, row['source'])
        (checkout/'install.sh').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$HUB_CALLS"\n')
    env = dict(os.environ, HUB_CALLS=str(temporary/'calls'))
    result = subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','linux_taskbar_window_count'],env=env,text=True,capture_output=True)
    assert result.returncode == 0, result.stderr
    assert (temporary/'calls').read_text()=='--default\n'
    owner_installer = projects/'linux_taskbar_window_count/install.sh'
    original = owner_installer.read_text()
    owner_installer.write_text(
        '#!/bin/sh\nprintf "%s %s <%s>\\n" "$INSTALLER_NO_REBOOT" "$ISC_NO_REBOOT" "$*" >> "$HUB_CALLS"\n'
    )
    (temporary/'calls').write_text('')
    commands = (
        (['--select', 'linux_taskbar_window_count'], '--default'),
        (['--configure', 'linux_taskbar_window_count'], ''),
    )
    for arguments, expected in commands:
        inv_env = dict(env, INSTALLER_NO_REBOOT='0', ISC_NO_REBOOT='0')
        master, slave = pty.openpty()
        try:
            result = subprocess.run(
                ['bash', str(root/'install.sh'), '--projects-dir', str(projects), *arguments],
                env=inv_env, text=True, stdin=slave, stdout=slave, stderr=subprocess.PIPE, timeout=15,
            )
        finally:
            os.close(slave)
            os.close(master)
        assert result.returncode == 0, (arguments, result.stderr)
        assert (temporary/'calls').read_text().splitlines()[-1] == f'1 1 <{expected}>', (
            arguments, (temporary/'calls').read_text()
        )
    owner_installer.write_text(original)
    before = (temporary/'calls').read_bytes()
    for args in (['--select','unknown'],['--select',''],['--select','codex,codex'],['--projects-dir',str(root/'nested'),'--select','codex']):
        result = subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),*args],env=env,text=True,capture_output=True)
        assert result.returncode != 0, (args,result.stdout)
        assert (temporary/'calls').read_bytes()==before
    result = subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','codex','--dry-run'],env=env,text=True,capture_output=True)
    assert result.returncode==0 and str(projects/'codex') in result.stdout, result.stderr
    assert (temporary/'calls').read_bytes()==before
    subprocess.run(['git','-C',str(projects/'codex'),'remote','set-url','origin','https://github.com/mikaeltorni/notes.git'],check=True)
    result = subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','codex'],env=env,text=True,capture_output=True)
    assert result.returncode != 0 and (temporary/'calls').read_bytes()==before, result.stderr

    canonical = projects / 'linux_coding_agents_status_bar'
    former = projects / 'claude_code_status_bar'
    canonical.rename(former)
    subprocess.run(['git', '-C', str(former), 'remote', 'set-url', 'origin',
                    'https://github.com/mikaeltorni/claude_code_status_bar.git'], check=True)
    (former / 'install.sh').write_text('#!/bin/sh\nprintf "codex_tui\\tCodex\\ton\\n"\n')
    command = ['bash', str(root / 'install.sh'), '--offline', '--projects-dir', str(projects),
               '--list-components', 'linux_coding_agents_status_bar']
    reused = subprocess.run(command, env=env, text=True, capture_output=True)
    assert reused.returncode == 0 and reused.stdout.startswith('codex_tui\t'), reused.stderr
    assert former.is_dir() and not canonical.exists()
    subprocess.run(['git', '-C', str(former), 'remote', 'set-url', 'origin',
                    'https://github.com/mikaeltorni/notes.git'], check=True)
    rejected = subprocess.run(command, env=env, text=True, capture_output=True)
    assert rejected.returncode == 2, rejected.stderr
print('PASS: public-only linked checkouts, external install routing, safe dry run, invalid names/paths/origins preserve state')

with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    projects = sandbox/'projects'
    calls = sandbox/'calls'
    base = 'linux_codex_claude_code_setup'
    packages = 'linux_installations_setup'
    status = 'linux_coding_agents_status_bar'
    monitor = 'linux_taskbar_agentic_coding_cli_status_bar'
    titles = 'linux_kitty_terminal_description'
    tts = 'linux_codex_claude_code_tts_announcements'
    cases = (
        (status, 'codex_tui', 'codex_cli'), (status, 'qwen_tui', 'qwen_cli'),
        (status, 'openrouter_tui', 'openrouter_cli'), (status, 'nvidia_tui', 'codex_cli'),
        (status, 'claude_tui', 'claude_code'), (status, 'grok_tui', 'grok_cli'),
        (status, 'cline_tui', 'cline_cli'), (monitor, 'codex_monitor', 'codex_cli'),
        (monitor, 'claude_code_monitor', 'claude_code'), (monitor, 'grok_monitor', 'grok_cli'),
        (monitor, 'opencode_go_monitor', 'opencode_cli'), (monitor, 'vibe_monitor', 'vibe_cli'),
        (titles, 'claude_hook', 'claude_code'),
        (titles, 'kitty_remote_control', 'terminal'), (monitor, 'tmux_console', 'tmux'),
    )
    catalogs = {
        base: sorted({required for _, _, required in cases} | {
            'skill-ssh-vm', 'dispatch-skill-github-seo', 'dispatch-skill-github-portfolio-scan',
        }),
        **{owner: [component for name, component, _ in cases if owner == name]
           for owner in (status, monitor, titles)},
        tts: ['codex_notify'],
        packages: ['terminal', 'tmux'],
    }
    for owner, components in catalogs.items():
        checkout = projects/owner
        init_owner(checkout, f'https://github.com/mikaeltorni/{owner}')
        records = ''.join(f'{key}\\t{key}\\ton\\n' for key in components)
        (checkout/'install.sh').write_text(
            '#!/bin/sh\nset -eu\ncase "$1" in\n'
            f'--list-components) printf "{records}" ;;\n'
            '--detect) case "${PWD##*/}" in '
            f'{base}|{packages}) state="$HUB_INSTALLED" ;; *) state="$PWD/selected" ;; esac; '
            'if [ -f "$state" ]; then installed_ids="$(cat "$state")"; fi' + DETECT_CATALOG + ' ;;\n'
            '--select|--reconfigure) printf "%s:%s\\n" "${PWD##*/}" "$*" >> "$HUB_CALLS"; '
            f'case "${{PWD##*/}}" in {base}|{packages}) printf "%s" "$2" > "$HUB_INSTALLED" ;; *) printf "%s" "$2" > "$PWD/selected" ;; esac ;;\n'
            'esac\n'
        )
    (projects/tts/'install.sh').write_text(
        '#!/bin/sh\ncase "$1" in\n'
        '--list-components) printf "codex_notify\\tHook\\ton\\n" ;;\n'
        '*) printf "%s|%s|%s\\n" "$TTS_CLI_SETUP_DIR" "$TTS_CLI_SETUP_OFFLINE" "$*" >> "$HUB_CALLS" ;;\n'
        'esac\n'
    )
    commands = sandbox/'bin'
    commands.mkdir()
    for executable in ('bash', 'dirname', 'python3', 'git', 'cat', 'env'):
        (commands/executable).symlink_to('/usr/bin/' + executable)
    # Isolate direct provider edges with the transitive Cline runtime present.
    for executable, version in (('node', 'v22.1.0'), ('npm', '10.0.0')):
        binary = commands/executable
        binary.write_text(f'#!/bin/sh\necho {version}\n')
        binary.chmod(0o755)
    sudo = commands/'sudo'
    sudo.write_text('#!/bin/sh\n[ "$1" = -- ] && shift\nexec "$@"\n')
    sudo.chmod(0o755)
    env = dict(os.environ, HOME=str(sandbox/'home'), PATH=str(commands),
               HUB_CALLS=str(calls), HUB_INSTALLED=str(sandbox/'installed'))
    env.pop('TTS_CLI_SETUP_DIR', None)
    env.pop('TTS_CLI_SETUP_OFFLINE', None)
    argv = ['bash', str(root/'install.sh'), '--projects-dir', str(projects), '--offline']
    commands_by_id = {key: command for row in json.loads((root/'repositories.json').read_text())
                      for key, command in row.get('runtime_commands', {}).items()}
    version_lines = {
        'codex': 'codex-cli 0.177.3-alpha.1+fixture',
        'claude': '2.1.358 (Claude Code)',
        'cline': '3.0.76',
        'grok': 'grok 1.0.104 (c886b8920efa) [stable]',
        'qwen': 'codex-cli 0.177.3',
        'openr': 'codex-cli 0.177.3',
        'opencode': 'opencode v2.4.3',
        'vibe': 'vibe 3.2.9',
        'tmux': 'tmux 3.2a',
        'kitty': 'kitty 0.41.1 created by Kovid Goyal',
    }
    for key, executable in commands_by_id.items():
        binary = commands/executable
        flag = '-V' if executable == 'tmux' else '--version'
        binary.write_text(f'#!/bin/sh\n[ "$1" = "{flag}" ] && [ "$(cat "$HUB_INSTALLED")" = "{key}" ] '
                          f'&& echo "{version_lines[executable]}"\n')
        binary.chmod(0o755)
    for owner, component, required in cases:
        providing_owner = packages if required in ('terminal', 'tmux') else base
        (sandbox/'installed').unlink(missing_ok=True)
        calls.unlink(missing_ok=True)
        selected = ['--select', owner, '--components', component]
        result = subprocess.run(argv + selected, env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0, (component, result.stderr)
        assert calls.read_text().splitlines() == [
            f'{providing_owner}:--select {required}', f'{owner}:--select {component}',
        ], (component, calls.read_text())
        calls.unlink()
        configured = ['--reconfigure', owner, '--components', component]
        result = subprocess.run(argv + configured, env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0, (component, result.stderr)
        assert calls.read_text().splitlines() == [f'{owner}:--reconfigure {component}'], calls.read_text()
    result = subprocess.run(argv + ['--select', tts, '--components', 'codex_notify'],
                            env=env, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert calls.read_text().splitlines()[-1] == f'{projects/base}|1|--select codex_notify'
    for owner, component, key in ((titles, 'kitty_remote_control', 'terminal'),
                                  (monitor, 'tmux_console', 'tmux'), (status, 'codex_tui', 'codex_cli')):
        binary = commands/commands_by_id[key]
        binary.write_text('#!/bin/sh\nexit 19\n')
        (sandbox/'installed').write_text(key)
        calls.unlink(missing_ok=True)
        result = subprocess.run(argv + ['--select', owner, '--components', component],
                                env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 2 and f'required components still absent: {key}' in result.stderr, result
        assert calls.read_text().splitlines() == [f'{base if key == "codex_cli" else packages}:--select {key}']
    (sandbox/'installed').write_text('codex_cli')
    binary = commands/'codex'
    binary.write_text('#!/bin/sh\necho "warning: found incompatible runtime version 0.177.3"\n')
    calls.unlink()
    codex_action = argv + ['--select', status, '--components', 'codex_tui']
    invalid = subprocess.run(codex_action, env=env, text=True, capture_output=True, timeout=10)
    assert invalid.returncode == 2 and 'required components still absent: codex_cli' in invalid.stderr, invalid
    assert calls.read_text().splitlines() == [f'{base}:--select codex_cli']
    binary.write_text('#!/bin/sh\necho "codex-cli 0.177.3"\n')
    calls.unlink()
    repaired = subprocess.run(codex_action, env=env, text=True, capture_output=True, timeout=10)
    assert repaired.returncode == 0, repaired.stderr
    assert calls.read_text().splitlines() == [f'{status}:--select codex_tui']

    native_locations = (
        ('codex_cli', '.local/share/linux_codex_claude_code_setup/npm/bin', 'codex-cli 0.177.3'),
        ('cline_cli', '.local/share/linux_codex_claude_code_setup/cline-npm/bin', '3.0.76'),
        ('vibe_cli', '.local/share/uv/tools/mistral-vibe/bin', 'vibe 3.2.9'),
        ('grok_cli', '.grok/bin', 'grok 1.0.104 (c886b8920efa) [stable]'),
        ('opencode_cli', '.opencode/bin', '2.4.3'),
    )
    for key, location, version in native_locations:
        executable = commands_by_id[key]
        owner, component = next((name, component) for name, component, required in cases if required == key)
        (commands/executable).unlink()
        binary = sandbox/'home'/location/executable
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_text(f'#!/bin/sh\n[ "$1" = --version ] && echo "{version}"\n')
        binary.chmod(0o755)
        calls.unlink()
        (sandbox/'installed').unlink(missing_ok=True)
        result = subprocess.run(argv + ['--select', owner, '--components', component],
                                env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0, (key, result.stderr)
        assert calls.read_text().splitlines() == [f'{owner}:--select {component}'], key
    (projects/packages).rename(sandbox/'package-source')
    calls.unlink()
    (commands/'tmux').write_text('#!/bin/sh\nexec /bin/sleep 30\n')
    hung = subprocess.run(argv + ['--select', monitor, '--components', 'tmux_console'],
                          env=env, text=True, capture_output=True, timeout=10)
    assert hung.returncode == 2 and packages in hung.stderr and not calls.exists(), hung
    for executable in ('tmux', 'kitty'):
        binary = commands/executable
        binary.write_text(f'#!/bin/sh\necho "{executable} 3.2.1"\n')
        binary.chmod(0o755)
    for owner, component in ((titles, 'kitty_remote_control'), (monitor, 'tmux_console')):
        result = subprocess.run(argv + ['--select', owner, '--components', component],
                                env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0 and not (projects/packages).exists(), result.stderr
        assert calls.read_text().splitlines()[-1] == f'{owner}:--select {component}'
print('PASS: public status and hook prerequisites install before dependents and reuse existing bases')

# Exercise real Git clone routing using isolated public-URL-to-local fixtures.
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    seed = temp/'seed'
    subprocess.run(['git','init','-q','-b','master',str(seed)],check=True)
    (seed/'install.sh').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$HUB_CALLS"\n')
    subprocess.run(['git','-C',str(seed),'add','install.sh'],check=True)
    subprocess.run(['git','-C',str(seed),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','installer fixture'],check=True)
    remote = temp/'remotes/linux_taskbar_window_count.git'
    remote.parent.mkdir()
    subprocess.run(['git','clone','--bare','-q',str(seed),str(remote)],check=True)
    config = temp/'gitconfig'
    subprocess.run(['git','config','--file',str(config),'url.'+remote.parent.as_uri()+'/.insteadOf','https://github.com/mikaeltorni/'],check=True)
    projects = temp/'fresh-projects'
    env = dict(os.environ,GIT_CONFIG_GLOBAL=str(config),HUB_CALLS=str(temp/'calls'))
    result = subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','linux_taskbar_window_count','--offline'],env=env,text=True,capture_output=True)
    assert result.returncode != 0 and not projects.exists(), result.stderr
    for attempt in range(2):
        result = subprocess.run(['bash',str(root/'install.sh'),'--projects-dir',str(projects),'--select','linux_taskbar_window_count'],env=env,text=True,capture_output=True)
        assert result.returncode == 0, result.stderr
    assert (temp/'calls').read_text() == '--default\n--default\n'
    assert (projects/'linux_taskbar_window_count/.git').is_dir()
print('PASS: fresh public-URL clone, offline rejection and unchanged checkout reuse')

# The public prompt catalog is content-only. The linked profile should obtain
# the published Linux CLI Setup installer and select only the three default skills.
with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    projects = sandbox / 'projects'
    command = ['bash', str(root/'install.sh'), '--projects-dir', str(projects)]
    skills = 'skill-ssh-vm,dispatch-skill-github-seo,dispatch-skill-github-portfolio-scan'
    env = dict(os.environ)
    env.pop('PROGRAMMING_PROMPTS_DIR', None)
    preview = subprocess.run(command + ['--default', '--dry-run'], env=env, text=True, capture_output=True, timeout=10)
    assert preview.returncode == 0 and not projects.exists(), preview.stderr
    lines = preview.stdout.splitlines()
    assert len(lines) == 2, lines
    assert 'clone --single-branch --branch master -- https://github.com/mikaeltorni/linux_codex_claude_code_setup.git' in lines[0], lines[0]
    assert lines[1] == f'env PROGRAMMING_PROMPTS_DIR={projects}/programming_prompts bash {projects}/linux_codex_claude_code_setup/install.sh --select {skills}', lines[1]
    env['PROGRAMMING_PROMPTS_DIR'] = str(sandbox / 'explicit prompts checkout')
    override = subprocess.run(command + ['--default', '--dry-run'], env=env, text=True, capture_output=True, timeout=10)
    assert override.returncode == 0 and not projects.exists(), override.stderr
    assert f"PROGRAMMING_PROMPTS_DIR={env['PROGRAMMING_PROMPTS_DIR']}" in override.stdout, override.stdout
print('PASS: linked defaults use the public CLI Setup owner and select only its three default skills')
