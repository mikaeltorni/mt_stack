#!/usr/bin/env bash
# Exercise real external owners on a disposable Ubuntu GNOME VM.
set -euo pipefail
if [[ ${MT_STACK_VM_TEST:-} != 1 ]]; then
  printf 'Run only inside the test VM with MT_STACK_VM_TEST=1.\n' >&2
  exit 2
fi
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECTS="${MT_STACK_PROJECTS_DIR:-$HOME/projects}"
export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-/run/user/$(id -u)/gdm/Xauthority}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"
# Bound the whole installer tree, including nested Cargo calls from other owners.
high=6G
swap=1G
if [[ ${1:-} == install-workstation || ${1:-} == install-workstation-all ]]; then
  # Live USB package writes share this scope's memory budget with rustc.
  high=7680M
  swap=2G
fi
# Close the lock in children so background services cannot keep it indefinitely.
install=(flock -n -o "$XDG_RUNTIME_DIR/mt-stack-build.lock"
  systemd-run --user --scope --quiet -p "MemoryHigh=$high" -p MemoryMax=8G -p "MemorySwapMax=$swap"
  env CARGO_BUILD_JOBS=1 CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_LTO=off
  CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
  INSTALLER_NO_REBOOT=1 ISC_NO_REBOOT=1
  bash "$ROOT/install.sh" --projects-dir "$PROJECTS" --offline)
case ${1:-discovery} in
  discovery)
    owner_names=$(python3 - "$ROOT/repositories.json" <<'PY'
import json
import sys
from pathlib import Path

for row in json.loads(Path(sys.argv[1]).read_text()):
    if row.get('installer') and not row.get('dependency_only'):
        print(row['name'])
PY
)
    mapfile -t owners <<< "$owner_names"
    bash "$ROOT/tests/run_tests.sh"
    python3 "$ROOT/tests/check_vm_menus.py"
    bash "$ROOT/install.sh" --check
    for owner in "${owners[@]}"; do
      bash "$ROOT/install.sh" --projects-dir "$PROJECTS" --offline --list-components "$owner"
      bash "$PROJECTS/$owner/install.sh" --export-selection
      if bash "$PROJECTS/$owner/install.sh" --select __invalid_vm_component__; then
        printf 'Invalid component accepted: %s\n' "$owner" >&2
        exit 1
      fi
    done
    ;;
  install-desktop)
    for attempt in 1 2; do
      printf 'Real desktop and skills install: attempt %s\n' "$attempt"
      "${install[@]}" --select linux_codex_claude_code_setup,linux_automatic_window_tiling,linux_taskbar_window_count,linux_taskbar_monitor
    done
    ;;
  install-workstation)
    "${install[@]}" --workstation --default
    ;;
  install-workstation-all)
    "${install[@]}" --workstation --all
    ;;
  install-five|install-all)
    printf "Installing the historical five-owner selection only.\n" >&2
    "${install[@]}" --select linux_codex_claude_code_setup,codex,linux_automatic_window_tiling,linux_taskbar_window_count,linux_taskbar_monitor
    ;;
  install-codex)
    for attempt in 1 2; do
      printf 'Real Codex source build and install: attempt %s\n' "$attempt"
      "${install[@]}" --select codex
    done
    ;;
  installed)
    python3 - "$PROJECTS/programming_prompts" <<'PY'
from pathlib import Path
import sys
import json
import hashlib
import subprocess
source = Path(sys.argv[1])
skills = [source/'skills/ssh-vm/SKILL.md',
          source/'dispatch-skills/github-seo/SKILL.md',
          source/'dispatch-skills/github-portfolio-scan/SKILL.md']
for harness in ('.codex', '.claude'):
    for skill in skills:
        target = Path.home()/harness/'skills'/skill.parent.name/'SKILL.md'
        assert target.read_bytes() == skill.read_bytes(), str(target)
print(f'PASS: {len(skills)} exact native skills in each harness')
for owner in ('linux_codex_claude_code_setup', 'codex', 'linux_automatic_window_tiling', 'linux_taskbar_window_count', 'linux_taskbar_monitor'):
    installer = source.parent/owner/'install.sh'
    listing = subprocess.check_output(['bash', str(installer), '--list-components'], text=True)
    required = {line.split('\t')[0] for line in listing.splitlines() if line.split('\t')[2] == 'on'}
    if owner == 'linux_codex_claude_code_setup':
        required = {'skill-ssh-vm', 'dispatch-skill-github-seo', 'dispatch-skill-github-portfolio-scan'}
    detected = dict(line.split('\t') for line in subprocess.check_output(['bash', str(installer), '--detect'], text=True).splitlines())
    assert required and all(detected.get(component) in ('1', 'installed') for component in required), (owner, required, detected)
    print(f'PASS: {owner} detects every default component as installed')
receipt = json.loads((Path.home()/'.local/state/codex-fork/installed.json').read_text())
for name in ('codex', 'codex-code-mode-host'):
    binary = Path.home()/'.local/bin'/name
    assert hashlib.sha256(binary.read_bytes()).hexdigest() == receipt[name], name
PY
    for uuid in automatic-window-tiling@local workspace-window-count@local Resource_Monitor@Ory0n; do
      information="$(LC_ALL=C gnome-extensions info "$uuid")"
      printf '%s\n' "$information"
      [[ $information == *'State: ACTIVE'* ]]
    done
    [[ $(gsettings get org.gnome.shell disable-user-extensions) == false ]]
    [[ $(command -v codex) == "$HOME/.local/bin/codex" ]]
    [[ $(command -v codex-code-mode-host) == "$HOME/.local/bin/codex-code-mode-host" ]]
    codex --version
    codex --help
    codex-code-mode-host --help
    python3 "$ROOT/tests/check_vm_code_mode.py"
    env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin bash -lc 'set -e; test "$(command -v codex)" = "$HOME/.local/bin/codex"; test "$(command -v codex-code-mode-host)" = "$HOME/.local/bin/codex-code-mode-host"; codex --version'
    ;;
  workstation-focus-notifications)
    [[ $(gsettings get org.gnome.desktop.wm.preferences focus-new-windows) == "'strict'" ]]
    [[ $(gsettings get org.gnome.desktop.notifications show-banners) == true ]]
    information="$(LC_ALL=C gnome-extensions info screenshot-no-notification@local)"
    [[ $information == *'State: ACTIVE'* ]]
    printf 'PASS: strict focus, general banners enabled and screenshot suppression active\n'
    ;;
  workstation-installed)
    MT_STACK_VM_TEST=1 bash "$ROOT/tests/check_vm_stack.sh" workstation-focus-notifications
    MT_STACK_VM_TEST=1 bash "$ROOT/tests/check_vm_stack.sh" workstation-panel
    for uuid in task-workspaces@local active-monitor-placement@local monitor-window-hotkeys@local \
      workspace-number-indicator@local window-move-resize@local automatic-window-tiling@local \
      window-selection-indicator@local; do
      information="$(LC_ALL=C gnome-extensions info "$uuid")"
      [[ $information == *'State: ACTIVE'* ]]
      printf 'PASS: %s active\n' "$uuid"
    done
    systemctl --user is-active --quiet task-workspaces.service
    systemctl --user is-active --quiet window-placement-tiling.service
    [[ $(gsettings get org.gnome.desktop.interface clock-show-weekday) == true ]]
    [[ $(gsettings get org.gnome.desktop.interface color-scheme) == "'prefer-dark'" ]]
    [[ $(gsettings get org.gnome.mutter dynamic-workspaces) == false ]]
    [[ $(gsettings get org.gnome.desktop.wm.preferences num-workspaces) == 8 ]]
    for tool in git curl gpg jq tmux gnome-extensions xdotool cc python3 kitty cursor tws; do
      command -v "$tool"
    done
    /usr/bin/python3 - "$ROOT" "$PROJECTS" <<'PY'
import json
from pathlib import Path
import subprocess
import sys

from gi.repository import Gio

root, projects = map(Path, sys.argv[1:])
profile = json.loads((root / 'workstation.json').read_text())
command = ['bash', root / 'install.sh', '--workstation', '--offline', '--projects-dir', projects]
detected = subprocess.check_output([*command, '--detect'], text=True, stderr=subprocess.PIPE)
installed = {tuple(line.split('\t')[:2]) for line in detected.splitlines() if line.endswith('\tinstalled')}
expected = {(row['name'], component) for row in profile for component in row['default_components']}
assert expected <= installed, ('Missing workstation defaults', sorted(expected - installed))
exported = json.loads(subprocess.check_output([*command, '--export-selection'], text=True, stderr=subprocess.PIPE))
selected = {
    (owner, component)
    for owner, row in exported['repos'].items() if row['enabled']
    for component, selection in row['components'].items() if selection['on']
}
assert selected == expected, ('Different exported defaults', sorted(selected ^ expected))
print(f'PASS: all {len(expected)} workstation defaults detected across {len({owner for owner, _ in expected})} owners')

terminal_profiles = Gio.Settings.new('org.gnome.Terminal.ProfilesList')
profile_id = terminal_profiles.get_string('default')
terminal = Gio.Settings.new_with_path(
    'org.gnome.Terminal.Legacy.Profile', f'/org/gnome/terminal/legacy/profiles:/:{profile_id}/',
)
assert not terminal.get_boolean('use-theme-colors')
assert terminal.get_string('background-color') == 'rgb(0,0,0)'
assert terminal.get_string('foreground-color') == 'rgb(255,255,255)'
print('PASS: GNOME Terminal has the configured dark appearance')

package_installer = projects / 'linux_installations_setup' / 'install.sh'
metadata = subprocess.check_output(
    ['bash', package_installer, '--list-favorite-components'], text=True, stderr=subprocess.PIPE,
)
candidate_groups = [
    ['cursor.desktop'],
    ['org.gnome.Nautilus.desktop'],
    ['org.gnome.Settings.desktop', 'gnome-control-center.desktop'],
    ['org.gnome.Notes.desktop', 'org.gnome.TextEditor.desktop'],
    ['update-manager.desktop'],
]
for row in metadata.splitlines():
    _, candidates, *default = row.split('\t')
    if not default or default[0] == 'on':
        candidate_groups.append(candidates.split(','))
available = {application.get_id() for application in Gio.AppInfo.get_all()}
required_pins = set()
for group in candidate_groups:
    desktop_id = next((item for item in group if item in available), None)
    if desktop_id:
        required_pins.add(desktop_id)
live_pins = Gio.Settings.new('org.gnome.shell').get_strv('favorite-apps')
assert {'cursor.desktop', 'kitty.desktop'} <= required_pins, required_pins
assert required_pins <= set(live_pins), ('Missing pins', sorted(required_pins - set(live_pins)))
assert 'org.gnome.SystemMonitor.desktop' not in live_pins, live_pins
print('PASS: live GNOME favorites include the installed default launchers', ', '.join(sorted(required_pins)))

extension_list = projects / 'linux_programming_setup' / 'configs' / 'vsc_cursor_extensions'
extensions = {line.strip().lower() for line in extension_list.read_text().splitlines()
              if line.strip() and not line.lstrip().startswith('#')}
actual = set(subprocess.check_output(['cursor', '--list-extensions'], text=True).lower().splitlines())
assert extensions <= actual, ('Missing Cursor extensions', sorted(extensions - actual))
print(f'PASS: all {len(extensions)} configured Cursor extensions are installed')
PY
    ;;
  workstation-panel)
    panel=dash-to-panel@jderose9.github.com
    for uuid in "$panel" workspace-window-count@local Resource_Monitor@Ory0n; do
      information="$(LC_ALL=C gnome-extensions info "$uuid")"
      printf '%s\n' "$information"
      [[ $information == *'State: ACTIVE'* ]]
    done
    information="$(LC_ALL=C gnome-extensions info ubuntu-dock@ubuntu.com)"
    [[ $information == *'Enabled: No'* ]]
    [[ $(gsettings get org.gnome.shell disable-user-extensions) == false ]]
    [[ $(dconf read /org/gnome/shell/extensions/dash-to-panel/show-favorites) == true ]]
    systemctl --user is-enabled --quiet dash-to-panel-reapply.service
    python3 - <<'PY'
import re
import subprocess

width, height = map(int, subprocess.check_output(['xdotool', 'getdisplaygeometry'], text=True).split())
output = subprocess.check_output(['xprop', '-root', '_NET_WORKAREA'], text=True)
areas = list(map(int, re.findall(r'-?\d+', output.split('=', 1)[1])))
assert areas and len(areas) % 4 == 0, output
for offset in range(0, len(areas), 4):
    x, y, usable_width, usable_height = areas[offset:offset + 4]
    assert (x, y, usable_width) == (0, 0, width) and 0 < usable_height < height, (
        'expected a bottom-only reservation on a single X11 display', (width, height), (x, y, usable_width, usable_height)
    )
print('PASS: every workspace reserves space only at the bottom of the display')
PY
    ;;
  *)
    printf 'Usage: MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh [discovery|install-desktop|install-codex|install-five|install-all|install-workstation|install-workstation-all|installed|workstation-panel|workstation-focus-notifications|workstation-installed]\n' >&2
    exit 2
    ;;
esac
printf 'PASS: VM phase %s\n' "${1:-discovery}"
