"""Check the opt-in workstation installer through the hub CLI."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile

from owner_fixtures import ACC_INSTALL, init_owner, install_counter

root = Path(__file__).resolve().parents[1]
base = 'linux_installations_setup'
desktop = 'linux_configuration_setup'
base_components = 'git,curl,gpg,jq,tmux,gnome_tooling,build_tools,python_runtime,desktop_utils,terminal'
desktop_components = 'clock_calendar,hide_notification_banners,new_window_focus,dark_mode,favorites,terminal_theme,kitty_defaults,tmux_defaults,dash_to_panel'
new_owners = (
    'linux_installation_scripts_functions',
    'linux_coding_agents_status_bar',
    'linux_taskbar_agentic_coding_cli_status_bar',
    'linux_kitty_terminal_description',
    'linux_lmstudio_local_agents',
    'linux_codex_claude_code_tts_announcements',
    'linux_luks_configuration',
)
expected = (
    (base, base_components),
    ('linux_task_workspaces', 'task_workspaces'),
    ('linux_active_monitor_placement', 'active_monitor_placement'),
    ('linux_monitor_window_hotkeys', 'monitor_window_hotkeys'),
    ('linux_hotkey_setup', 'screenshot,workspace_behavior,workspace_switch_1,workspace_switch_2,workspace_switch_3,workspace_switch_4,workspace_switch_5,workspace_switch_6,workspace_switch_7,workspace_switch_8,workspace_move_modifier,window_placement_tiling'),
    ('linux_workspaces_setup', 'workspace_send_mode,workspace_popup'),
    ('linux_hotkey_window_tools', 'move_hotkey,resize_hotkey,open_kitty_sort_hotkey'),
    ('linux_automatic_window_tiling', 'keybinding,per_app_widths,portrait_stacking'),
    ('linux_taskbar_window_count', 'badge_position,count_threshold,workspace_scope,badge_appearance'),
    ('linux_taskbar_monitor', 'rm_refresh_interval,rm_gradient_colors,rm_vram,rm_per_disk,rm_panel_spacing,rm_hide_eth_icon,rm_process_popup'),
    ('linux_programming_setup', 'cursor,cursor_extensions,cursor_skills'),
    (desktop, desktop_components),
    ('linux_window_selection_indicator', 'outline'),
    ('linux_codex_claude_code_setup', ''),
    ('linux_agent_command_center', ''),
    ('linux_keyboard_workflows', ''),
    *((owner, '') for owner in new_owners),
    ('programming_prompts', ''),
    ('codex', ''),
)

with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    projects = sandbox / 'projects'
    bin_dir = sandbox / 'bin'
    bin_dir.mkdir()
    for name, key, flag in (('tmux', 'tmux', '-V'), ('kitty', 'terminal', '--version')):
        binary = bin_dir / name
        binary.write_text(f'#!/bin/sh\n[ "$1" = "{flag}" ] && [ -f "$HUB_STATE/{key}" ] && echo "{name} 3.2.1"\n')
        binary.chmod(0o755)
    node = bin_dir / 'node'
    node.write_text('#!/bin/sh\ncat "$HUB_STATE/node-version"\n')
    node.chmod(0o755)
    npm = bin_dir / 'npm'
    npm.write_text('#!/bin/sh\nprintf "10.0.0\\n"\n')
    npm.chmod(0o755)
    (sandbox / 'node-version').write_text('v22.1.0\n')
    calls = sandbox / 'calls'
    receipt_paths = sandbox / 'receipt-paths'
    sudo = bin_dir / 'sudo'
    sudo.write_text('#!/bin/sh\n[ "$1" = "--" ] && shift\nexport HUB_ELEVATED=yes\nexec "$@"\n')
    sudo.chmod(0o755)
    environment = dict(os.environ, PATH=str(bin_dir) + ':' + os.environ['PATH'], HUB_CALLS=str(calls),
                       HUB_RECEIPT_PATHS=str(receipt_paths), ISC_RECEIPT_DIR=str(sandbox / 'user-receipts'),
                       HUB_PROJECTS=str(projects), HUB_STATE=str(sandbox), HOME=str(sandbox/'home'),
                       HUB_REPOS=' '.join(owner for owner, _ in expected))
    environment.pop('WINDOW_SELECTION_INDICATOR_DIR', None)
    environment.pop('HUB_INDICATOR_OVERRIDE', None)
    environment.pop('LIS_INSTALL_SH', None)
    environment.pop('CFG_LIS_INSTALL_SH', None)
    for variable in ('PGS_PROJECTS_DIR', 'PGS_PROGRAMMING_PROMPTS_DIR', 'PGS_CURSOR_SKILLS_REPOS',
                     'PROJECTS_DIR', 'PROGRAMMING_PROMPTS_DIR', 'CURSOR_SKILLS_REPOS'):
        environment.pop(variable, None)
    command = ['bash', str(root / 'install.sh'), '--projects-dir', str(projects)]
    listed = subprocess.run(command + ['--workstation', '--list'], env=environment, text=True, capture_output=True, timeout=10)
    assert listed.returncode == 0, listed.stderr
    assert [line.split('\t')[0] for line in listed.stdout.splitlines()] == [owner for owner, _ in expected], listed.stdout
    public = subprocess.run(command + ['--list'], env=environment, text=True, capture_output=True, timeout=10)
    assert public.returncode == 0, public.stderr
    public_names = {line.split('\t')[0] for line in public.stdout.splitlines()}
    public_repos = ' '.join(line.split('\t')[0] for line in public.stdout.splitlines())
    assert set(new_owners) <= public_names
    assert {base, desktop, 'linux_agent_command_center', 'linux_keyboard_workflows'} <= public_names
    missing = subprocess.run(command + ['--workstation', '--default', '--dry-run'], env=environment, text=True, capture_output=True, timeout=10)
    assert missing.returncode == 2 and base in missing.stderr and not projects.exists(), missing.stderr
    counter = sandbox/'home'/'.local/bin/linux_codex_token_counter.py'
    counter.parent.mkdir(parents=True, exist_ok=True)
    install_counter(counter)
    extension = sandbox/'home/.local/share/gnome-shell/extensions/monitor-window-hotkeys@local'
    fixture = sandbox/'monitor-fixture'
    (fixture/'schemas').mkdir(parents=True)
    schema = 'org.gnome.shell.extensions.monitor-window-hotkeys'
    (fixture/'metadata.json').write_text(json.dumps({'uuid': extension.name, 'settings-schema': schema}))
    (fixture/'extension.js').write_text('export default class Extension {}')
    (fixture/'schemas/test.gschema.xml').write_text(
        f'<schemalist><schema id="{schema}" path="/test/"><key name="test" type="b">'
        '<default>false</default></key></schema></schemalist>')
    subprocess.run(['glib-compile-schemas', str(fixture/'schemas')], check=True, timeout=10)
    for owner, components in expected:
        checkout = projects / owner
        init_owner(checkout, f'https://github.com/mikaeltorni/{owner}')
        metadata = ''.join(f"{name}\\t{name}\\ton\\n" for name in (*filter(None, components.split(',')), 'optional'))
        if owner == base:
            metadata += 'nodejs\\tNode.js 22\\ton\\n'
        if owner == 'linux_codex_claude_code_setup':
            metadata += 'cline_cli\\tCline\\ton\\n'
        context_check = (
            '''
case "$*" in
  "--select cursor_skills") test "$PGS_OFFLINE" = 1 || exit 18 ;;
  "--select cursor_extensions,cursor_skills"|--detect)
    test "$PGS_PROJECTS_DIR" = "${HUB_PGS_PROJECTS:-$HUB_PROJECTS}" &&
      test "$PGS_PROGRAMMING_PROMPTS_DIR" = "${HUB_PGS_PROMPTS:-$HUB_PROJECTS/programming_prompts}" &&
      test "$PGS_CURSOR_SKILLS_REPOS" = "${HUB_PGS_REPOS:-$HUB_REPOS}" &&
      test "$PROJECTS_DIR" = "$PGS_PROJECTS_DIR" &&
      test "$PROGRAMMING_PROMPTS_DIR" = "$PGS_PROGRAMMING_PROMPTS_DIR" &&
      test "$CURSOR_SKILLS_REPOS" = "$PGS_CURSOR_SKILLS_REPOS" || exit 14 ;;
esac
''' if owner == 'linux_programming_setup' else ''
        )
        if owner == desktop:
            context_check = '''
case "$1" in
  --select|--detect|--reconfigure)
    test "$CFG_LIS_INSTALL_SH" = "${HUB_FAVORITE_OVERRIDE:-$HUB_PROJECTS/linux_installations_setup/install.sh}" &&
      test "$LIS_INSTALL_SH" = "$CFG_LIS_INSTALL_SH" || exit 16 ;;
esac
'''
        if owner == 'linux_agent_command_center':
            context_check = '''
case "$*" in
  --default|--detect)
    test "$CODEX_TOKEN_COUNTER_DIR" = "$HUB_PROJECTS/linux_codex_token_counter_dep" || exit 16
    test "$WINDOW_SELECTION_INDICATOR_DIR" = "${HUB_INDICATOR_OVERRIDE:-$HUB_PROJECTS/linux_window_selection_indicator}" || exit 15 ;;
esac
'''
        if owner == 'linux_keyboard_workflows':
            context_check = 'test "$AGENT_COMMAND_CENTER_DIR" = "$HUB_PROJECTS/linux_agent_command_center" || exit 17\n'
        detection = 'printf "cursor_skills\\tinstalled\\n"' if owner == 'linux_programming_setup' else ':'
        if owner in ('linux_agent_command_center', 'linux_keyboard_workflows', desktop):
            key = 'favorites' if owner == desktop else 'optional'
            detection = f'printf "{key}\\tinstalled\\n"'
        if owner == base:
            detection = 'for key in tmux terminal; do if [ -f "$HUB_STATE/$key" ]; then printf "%s\\tinstalled\\n" "$key"; fi; done'
        elif owner == 'linux_monitor_window_hotkeys':
            detection = 'if [ -f "$HUB_STATE/monitor_window_hotkeys" ]; then printf "monitor_window_hotkeys\\tinstalled\\n"; fi'
        record_install = '''
case ",${2:-}," in
  *,monitor_window_hotkeys,*)
    dest="$HOME/.local/share/gnome-shell/extensions/monitor-window-hotkeys@local"
    mkdir -p "$dest"
    cp -R "$HUB_STATE/monitor-fixture/." "$dest/" ;;
esac
for key in tmux terminal monitor_window_hotkeys; do
  case ",${2:-}," in
    *,"$key",*) touch "$HUB_STATE/$key" ;;
  esac
done
case ",${2:-}," in
  *,nodejs,*) if [ "${HUB_KEEP_OLD_NODE:-}" != yes ]; then printf "v22.1.0\n" > "$HUB_STATE/node-version"; fi ;;
esac
'''
        (checkout / 'install.sh').write_text(
            '#!/bin/sh\n' + context_check + 'case "$1" in\n'
            f'--list-components) printf "{metadata}" ;;\n'
            f'--detect) {detection} ;;\n'
            '*) test "${HUB_FAIL_OWNER:-}" != "${PWD##*/}" || exit 16; printf "%s %s %s %s\\n" "${PWD##*/}" "${HUB_ELEVATED:-no}" "$INSTALLER_NO_REBOOT" "$*" >> "$HUB_CALLS"; printf "%s\\n" "$ISC_RECEIPT_DIR" >> "$HUB_RECEIPT_PATHS"; '
            + ACC_INSTALL + record_install + ' ;;\nesac\n'
        )
    prompts = projects / 'programming_prompts'
    (prompts / 'scripts').mkdir()
    (prompts / 'scripts/global_instructions.py').touch()
    offline_cursor = command + ['--offline', '--select', 'linux_programming_setup',
                                '--components', 'cursor_skills']
    for flags, status in (([], 2), (['--dry-run'], 0)):
        result = subprocess.run(offline_cursor + flags, env=environment, text=True, capture_output=True, timeout=10)
        assert result.returncode == status and str(prompts/'skills') in result.stderr, result
        assert not calls.exists(), result
    (prompts/'skills').mkdir()
    result = subprocess.run(offline_cursor, env=environment, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and calls.read_text().endswith('--select cursor_skills\n'), result
    calls.unlink()
    receipt_paths.unlink()
    preview = subprocess.run(command + ['--workstation', '--default', '--dry-run'], env=environment, text=True, capture_output=True, timeout=10)
    assert preview.returncode == 0 and not calls.exists(), preview.stderr
    assert preview.stdout.splitlines()[0].startswith('sudo -- env '), preview.stdout
    assert len(preview.stdout.splitlines()) == 1 + sum(bool(components) for _, components in expected), preview.stdout
    exported = subprocess.run(command + ['--workstation', '--export-selection'], env=environment, text=True, capture_output=True, timeout=10)
    assert exported.returncode == 0, exported.stderr
    defaults = json.loads(exported.stdout)['repos']
    assert defaults[desktop]['components']['dash_to_panel'] == {'on': 1, 'uninstall': 0}, defaults[desktop]
    assert defaults[desktop]['components']['favorites'] == {'on': 1, 'uninstall': 0}, defaults[desktop]
    assert defaults['linux_agent_command_center'] == {
        'enabled': 0, 'components': {'optional': {'on': 1, 'uninstall': 0}},
    }, defaults['linux_agent_command_center']
    assert defaults['linux_keyboard_workflows']['enabled'] == 0, defaults['linux_keyboard_workflows']
    detected = subprocess.run(command + ['--workstation', '--detect'], env=environment, text=True, capture_output=True, timeout=10)
    assert detected.returncode == 0, detected.stderr
    assert 'linux_programming_setup\tcursor_skills\tinstalled' in detected.stdout, detected.stdout
    applied = subprocess.run(command + ['--workstation', '--default'], env=environment, text=True, capture_output=True, timeout=10)
    assert applied.returncode == 0, applied.stderr
    expected_calls = []
    for owner, components in expected:
        if owner == 'linux_programming_setup':
            expected_calls.extend((
                f'{owner} yes 1 --select cursor',
                f'{owner} no 1 --select cursor_extensions,cursor_skills',
            ))
        elif components:
            expected_calls.append(f"{owner} {'yes' if owner == base else 'no'} 1 --select {components}")
    assert calls.read_text().splitlines() == expected_calls, calls.read_text()
    assert receipt_paths.read_text().splitlines() == [
        '/var/lib/mt-stack/receipts' if ' yes ' in call else str(sandbox / 'user-receipts')
        for call in expected_calls
    ], receipt_paths.read_text()
    custom_cursor_environment = dict(
        environment,
        PGS_PROJECTS_DIR=str(sandbox / 'custom projects'),
        PGS_PROGRAMMING_PROMPTS_DIR=str(sandbox / 'custom prompts'),
        PGS_CURSOR_SKILLS_REPOS='custom_repo another_repo',
        HUB_PGS_PROJECTS=str(sandbox / 'custom projects'),
        HUB_PGS_PROMPTS=str(sandbox / 'custom prompts'),
        HUB_PGS_REPOS='custom_repo another_repo',
    )
    (sandbox / "custom prompts/skills").mkdir(parents=True)
    result = subprocess.run(command + ['--workstation', '--select', 'linux_programming_setup',
                                        '--components', 'cursor_extensions,cursor_skills'],
                            env=custom_cursor_environment, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr
    result = subprocess.run(command + ['--select', 'linux_programming_setup',
                                        '--components', 'cursor_extensions,cursor_skills'],
                            env=dict(environment, HUB_REPOS=public_repos),
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr
    legacy_cursor_environment = dict(
        environment,
        PROJECTS_DIR=str(sandbox / 'legacy projects'),
        PROGRAMMING_PROMPTS_DIR=str(sandbox / 'legacy prompts'),
        CURSOR_SKILLS_REPOS='legacy_repo',
        HUB_PGS_PROJECTS=str(sandbox / 'legacy projects'),
        HUB_PGS_PROMPTS=str(sandbox / 'legacy prompts'),
        HUB_PGS_REPOS='legacy_repo',
    )
    result = subprocess.run(command + ['--select', 'linux_programming_setup',
                                        '--components', 'cursor_extensions,cursor_skills'],
                            env=legacy_cursor_environment, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr
    calls.unlink()
    reject = subprocess.run(command + ['--workstation', '--default', '--components', f'{desktop}=unknown'], env=environment, text=True, capture_output=True, timeout=10)
    assert reject.returncode == 2 and not calls.exists(), reject.stderr
    apply = subprocess.run(command + ['--workstation', '--select', f'{desktop},{base}'], env=environment, text=True, capture_output=True, timeout=10)
    assert apply.returncode == 0, apply.stderr
    assert calls.read_text().splitlines() == [
        f'{base} yes 1 --select {base_components}',
        f'{desktop} no 1 --select {desktop_components}',
    ], calls.read_text()
    configured = subprocess.run(command + ['--workstation', '--list-components', 'linux_agent_command_center'], env=environment, text=True, capture_output=True, timeout=10)
    assert configured.returncode == 0 and 'optional\toptional\ton' in configured.stdout, configured.stderr
    configured = subprocess.run(command + ['--workstation', '--list-components', desktop], env=environment, text=True, capture_output=True, timeout=10)
    assert configured.returncode == 0 and 'tmux_defaults\t' in configured.stdout and 'optional\toptional\toff' in configured.stdout, configured.stderr
    override = subprocess.run(command + ['--workstation', '--select', desktop, '--components', 'optional'], env=environment, text=True, capture_output=True, timeout=10)
    assert override.returncode == 0 and calls.read_text().splitlines()[-1] == f'{desktop} no 1 --select optional', override.stderr
    agents = subprocess.run(command + ['--workstation', '--select', 'linux_agent_command_center,linux_codex_claude_code_setup'], env=environment, text=True, capture_output=True, timeout=10)
    assert agents.returncode == 0, agents.stderr
    assert calls.read_text().splitlines()[-2:] == [
        'linux_codex_claude_code_setup no 1 --default',
        'linux_agent_command_center no 1 --default',
    ], calls.read_text()
    select = command + ['--workstation', '--select']
    calls.unlink()
    acc_only = subprocess.run(select + ['linux_agent_command_center'], env=environment, text=True, capture_output=True, timeout=10)
    assert acc_only.returncode == 0, acc_only.stderr
    assert calls.read_text().splitlines() == ['linux_agent_command_center no 1 --default'], calls.read_text()

    calls.unlink()
    installed_acc = sandbox / 'home/.local/bin/worktree_behind.py'
    installed_acc.unlink()
    incomplete = subprocess.run(select + ['linux_keyboard_workflows'], env=dict(environment, HUB_STALE_ACC='yes'),
                                text=True, capture_output=True, timeout=10)
    assert incomplete.returncode == 2 and 'worktree_behind.py' in incomplete.stderr, incomplete
    assert calls.read_text().splitlines() == ['linux_agent_command_center no 1 --default']
    calls.unlink()
    phrase = subprocess.run(select + ['linux_keyboard_workflows', '--components', 'optional'], env=environment, text=True, capture_output=True, timeout=10)
    assert phrase.returncode == 0, phrase.stderr
    assert calls.read_text().splitlines() == [
        'linux_agent_command_center no 1 --default',
        'linux_keyboard_workflows no 1 --select optional',
    ], calls.read_text()

    calls.unlink()
    explicit = subprocess.run(
        select + ['linux_keyboard_workflows,linux_agent_command_center', '--components', 'linux_agent_command_center=optional'],
        env=environment, text=True, capture_output=True, timeout=10,
    )
    assert explicit.returncode == 0, explicit.stderr
    assert calls.read_text().splitlines() == [
        'linux_agent_command_center no 1 --select optional',
        'linux_keyboard_workflows no 1 --default',
    ], calls.read_text()

    calls.unlink()
    installed_acc.unlink()
    reject_phrase = subprocess.run(select + ['linux_keyboard_workflows', '--components', 'unknown'], env=environment,
                                   text=True, capture_output=True, timeout=10)
    assert reject_phrase.returncode == 2 and not calls.exists(), reject_phrase.stderr
    failed_acc = subprocess.run(select + ['linux_keyboard_workflows'], env=dict(environment, HUB_FAIL_OWNER='linux_agent_command_center'),
                                text=True, capture_output=True, timeout=10)
    assert failed_acc.returncode == 2 and not calls.exists(), failed_acc.stderr

    reconfigured = subprocess.run(
        command + ['--workstation', '--reconfigure', 'linux_keyboard_workflows', '--components', 'optional'],
        env=environment, text=True, capture_output=True, timeout=10,
    )
    assert reconfigured.returncode == 0, reconfigured.stderr
    assert calls.read_text().splitlines() == [
        'linux_agent_command_center no 1 --default',
        'linux_keyboard_workflows no 1 --reconfigure optional',
    ], calls.read_text()
    calls.unlink()

    installed_acc.write_text('class WorktreeBehindCache: ...\n')
    stale_acc = subprocess.run(select + ['linux_keyboard_workflows'], env=environment,
                               text=True, capture_output=True, timeout=10)
    assert stale_acc.returncode == 0, stale_acc.stderr
    assert calls.read_text().splitlines() == [
        'linux_agent_command_center no 1 --default',
        'linux_keyboard_workflows no 1 --default',
    ], calls.read_text()
    calls.unlink()
    installed_acc.write_text('def compute_behind_count(path): ...\nclass WorktreeBehindCache: ...\n')
    reused_acc = subprocess.run(select + ['linux_keyboard_workflows'], env=environment,
                                text=True, capture_output=True, timeout=10)
    assert reused_acc.returncode == 0, reused_acc.stderr
    assert calls.read_text().splitlines() == ['linux_keyboard_workflows no 1 --default'], calls.read_text()
    installed_acc.unlink()

    for provider, component, dependent, part in (
        (base, 'tmux', desktop, 'tmux_defaults'),
        (base, 'nodejs', 'linux_keyboard_workflows', 'optional'),
        ('linux_agent_command_center', 'optional', 'linux_keyboard_workflows', 'optional'),
    ):
        calls.unlink(missing_ok=True)
        removal = subprocess.run(command + [
            '--workstation', '--uninstall', f'{provider},{dependent}',
            '--components', f'{provider}={component}', '--components', f'{dependent}={part}',
        ], env=environment, text=True, capture_output=True, timeout=10)
        assert removal.returncode == 0, removal.stderr
        assert calls.read_text().splitlines() == [
            f'{dependent} no 1 --uninstall {part}',
            f'{provider} {"yes" if provider == base else "no"} 1 --uninstall {component}',
        ], calls.read_text()

    favorite_override = str(sandbox / 'explicit package checkout' / 'install.sh')
    result = subprocess.run(command + ['--workstation', '--reconfigure', desktop, '--components', 'favorites'],
                            env=dict(environment, CFG_LIS_INSTALL_SH=favorite_override,
                                     HUB_FAVORITE_OVERRIDE=favorite_override),
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and calls.read_text().splitlines()[-1] == f'{desktop} no 1 --reconfigure favorites', result.stderr
    legacy_favorite_override = str(sandbox / 'legacy package checkout' / 'install.sh')
    result = subprocess.run(command + ['--select', desktop, '--components', 'favorites'],
                            env=dict(environment, LIS_INSTALL_SH=legacy_favorite_override,
                                     HUB_FAVORITE_OVERRIDE=legacy_favorite_override),
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and calls.read_text().splitlines()[-1] == f'{desktop} no 1 --select favorites', result.stderr
    result = subprocess.run(command + ['--select', desktop, '--components', 'favorites'],
                            env=environment, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and calls.read_text().splitlines()[-1] == f'{desktop} no 1 --select favorites', result.stderr
    custom_indicator = str(sandbox / 'explicit indicator checkout')
    with_override = dict(environment, WINDOW_SELECTION_INDICATOR_DIR=custom_indicator,
                         HUB_INDICATOR_OVERRIDE=custom_indicator)
    result = subprocess.run(command + ['--workstation', '--select', 'linux_agent_command_center'], env=with_override,
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 0 and calls.read_text().splitlines()[-1] == 'linux_agent_command_center no 1 --default', result.stderr
    names = ','.join(new_owners)
    for flags in ([], ['--workstation']):
        selected = subprocess.run(command + flags + ['--select', names, '--offline'], env=environment, text=True, capture_output=True, timeout=10)
        assert selected.returncode == 0, selected.stderr
        assert calls.read_text().splitlines()[-len(new_owners):] == [
            f'{owner} no 1 --default' for owner in new_owners
        ]
    assert all(defaults[owner]['enabled'] == 0 for owner in new_owners)
    for arguments, expected_consumer in (
        (['--select', 'linux_agent_command_center'], 'linux_agent_command_center no 1 --default'),
        (['--select', 'linux_agent_command_center', '--components', 'optional'],
         'linux_agent_command_center no 1 --select optional'),
        (['--select', 'linux_agent_command_center', '--components', 'linux_agent_command_center='],
         'linux_agent_command_center no 1 --select '),
        (['--reconfigure', 'linux_agent_command_center', '--components', 'optional'],
         'linux_agent_command_center no 1 --reconfigure optional'),
        (['--select', 'linux_codex_claude_code_setup', '--components', 'cline_cli'],
         'linux_codex_claude_code_setup no 1 --select cline_cli'),
    ):
        (sandbox / 'node-version').write_text('v18.19.1\n')
        calls.unlink(missing_ok=True)
        requested = command + ['--workstation', '--offline'] + arguments
        initial = subprocess.run(requested, env=environment, text=True, capture_output=True, timeout=10)
        assert initial.returncode == 0, (arguments, initial.stderr)
        assert calls.read_text().splitlines() == [
            f'{base} yes 1 --select nodejs', expected_consumer,
        ], (arguments, calls.read_text())
        calls.unlink()
        repeated = subprocess.run(requested, env=environment, text=True, capture_output=True, timeout=10)
        assert repeated.returncode == 0, (arguments, repeated.stderr)
        assert calls.read_text().splitlines() == [expected_consumer], (arguments, calls.read_text())

    (sandbox / 'node-version').write_text('v18.19.1\n')
    calls.unlink()
    query = subprocess.run(command + ['--workstation', '--list-components', 'linux_agent_command_center'],
                           env=environment, text=True, capture_output=True, timeout=10)
    assert query.returncode == 0 and not calls.exists(), query.stderr
    removed = subprocess.run(command + ['--workstation', '--uninstall', 'linux_agent_command_center',
                                         '--components', 'optional'],
                             env=environment, text=True, capture_output=True, timeout=10)
    assert removed.returncode == 0, removed.stderr
    assert calls.read_text().splitlines() == ['linux_agent_command_center no 1 --uninstall optional'], calls.read_text()
    calls.unlink()
    rejected = subprocess.run(command + ['--workstation', '--select', 'linux_agent_command_center'],
                              env=dict(environment, HUB_KEEP_OLD_NODE='yes'),
                              text=True, capture_output=True, timeout=10)
    assert rejected.returncode == 2 and 'required components still absent: nodejs' in rejected.stderr, rejected.stderr
    assert calls.read_text().splitlines() == [f'{base} yes 1 --select nodejs'], calls.read_text()
    (sandbox / 'node-version').write_text('v22.1.0\n')
    for broken in ('exit 19', 'echo invalid'):
        npm.write_text(f'#!/bin/sh\n{broken}\n')
        calls.unlink()
        rejected = subprocess.run(select + ['linux_agent_command_center'], env=environment,
                                  text=True, capture_output=True, timeout=10)
        assert rejected.returncode == 2 and 'required components still absent: nodejs' in rejected.stderr, rejected
        assert calls.read_text().splitlines() == [f'{base} yes 1 --select nodejs']
    npm.write_text('#!/bin/sh\necho 10.0.0\n')
    fetch_owner = new_owners[0]
    seed = sandbox / 'seed'
    (projects / fetch_owner).rename(seed)
    subprocess.run(['git', '-C', str(seed), 'add', 'install.sh'], check=True)
    subprocess.run(['git', '-C', str(seed), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'optional owner fixture'], check=True)
    remotes = sandbox / 'remotes'
    remotes.mkdir()
    subprocess.run(['git', 'clone', '--bare', '-q', str(seed), str(remotes / f'{fetch_owner}.git')], check=True)
    config = sandbox / 'gitconfig'
    subprocess.run(['git', 'config', '--file', str(config), f'url.{remotes.as_uri()}/.insteadOf', 'https://github.com/mikaeltorni/'], check=True)
    before = calls.read_bytes()
    reused = subprocess.run(command + ['--workstation', '--export-selection'], env=environment, text=True, capture_output=True, timeout=10)
    assert fetch_owner not in json.loads(reused.stdout)['repos']
    fetched = subprocess.run(command + ['--workstation', '--fetch', '--export-selection'], env=dict(environment, GIT_CONFIG_GLOBAL=str(config)), text=True, capture_output=True, timeout=10)
    assert fetched.returncode == 0, fetched.stderr
    snapshot = json.loads(fetched.stdout)['repos']
    assert snapshot[fetch_owner]['enabled'] == 0, snapshot[fetch_owner]
    for optional_owner in ('linux_agent_command_center', 'linux_keyboard_workflows'):
        assert snapshot[optional_owner]['enabled'] == 0
    assert calls.read_bytes() == before
    for owner, component, prerequisite, base_id in (
        (desktop, 'tmux_defaults', base, 'tmux'),
        (desktop, 'kitty_defaults', base, 'terminal'),
        ('linux_task_workspaces', 'task_workspaces', base, 'tmux'),
        ('linux_hotkey_window_tools', 'open_kitty_sort_hotkey', base, 'terminal'),
        ('linux_hotkey_setup', 'window_placement_tiling', 'linux_monitor_window_hotkeys', 'monitor_window_hotkeys'),
        ('linux_workspaces_setup', 'workspace_send_mode', 'linux_monitor_window_hotkeys', 'monitor_window_hotkeys'),
    ):
        if base_id == 'monitor_window_hotkeys' and extension.exists():
            shutil.rmtree(extension)
        (sandbox/base_id).unlink(missing_ok=True)
        calls.unlink(missing_ok=True)
        arguments = ['--workstation', '--select', owner, '--components', component]
        result = subprocess.run(command + arguments, env=environment, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0, (component, result.stderr)
        assert calls.read_text().splitlines() == [
            f"{prerequisite} {'yes' if prerequisite == base else 'no'} 1 --select {base_id}",
            f'{owner} no 1 --select {component}',
        ], (component, calls.read_text())
        calls.unlink()
        repeated = subprocess.run(command + arguments, env=environment, text=True, capture_output=True, timeout=10)
        assert repeated.returncode == 0, (component, repeated.stderr)
        assert calls.read_text().splitlines() == [f'{owner} no 1 --select {component}'], (component, calls.read_text())
    extension_owner = projects/'linux_monitor_window_hotkeys'
    extension_owner.rename(sandbox/'detached-monitor-checkout')
    (extension/'schemas/gschemas.compiled').write_bytes(b'')
    (extension/'metadata.json').write_text('{}')
    calls.unlink()
    stale_monitor = subprocess.run(command + ['--workstation', '--select', 'linux_workspaces_setup',
                                              '--components', 'workspace_send_mode'], env=environment,
                                   text=True, capture_output=True, timeout=10)
    assert stale_monitor.returncode == 2 and not calls.exists(), stale_monitor.stderr
    shutil.copytree(fixture, extension, dirs_exist_ok=True)
    result = subprocess.run(command + ['--workstation', '--select', 'linux_workspaces_setup',
                                       '--components', 'workspace_send_mode'], env=environment,
                            text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert calls.read_text().splitlines() == ['linux_workspaces_setup no 1 --select workspace_send_mode']
    assert not extension_owner.exists()
print('PASS: workstation profile isolation, ordering, checkout validation, privilege and component dispatch')
