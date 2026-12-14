"""Verify that either MT Stack profile can select every legacy installer owner."""

from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
legacy = {
    'linux_installation_scripts_functions', 'linux_installations_setup',
    'linux_configuration_setup', 'linux_taskbar_window_count',
    'linux_automatic_window_tiling', 'linux_hotkey_window_tools',
    'linux_monitor_window_hotkeys', 'linux_hotkey_setup', 'linux_workspaces_setup',
    'linux_task_workspaces', 'linux_lmstudio_local_agents', 'linux_programming_setup',
    'linux_coding_agents_status_bar', 'linux_taskbar_agentic_coding_cli_status_bar',
    'programming_prompts', 'codex', 'linux_codex_claude_code_setup',
    'linux_kitty_terminal_description', 'linux_codex_claude_code_tts_announcements',
    'linux_window_selection_indicator', 'linux_luks_configuration',
    'linux_agent_command_center', 'linux_taskbar_monitor', 'linux_keyboard_workflows',
}
retired = {'agent_command_center', 'claude_code_status_bar', 'phrase_automation'}
for profile in ([], ['--workstation']):
    result = subprocess.run(
        ['bash', str(root / 'install.sh'), *profile, '--list'],
        check=True, capture_output=True, text=True,
    )
    owners = {line.split('\t', 1)[0] for line in result.stdout.splitlines()}
    assert legacy <= owners, (profile, sorted(legacy - owners))
    assert 'linux_codex_token_counter_dep' not in owners
    assert owners.isdisjoint(retired), (profile, sorted(owners & retired))
print('PASS: both profiles expose all 24 legacy installer owners')
