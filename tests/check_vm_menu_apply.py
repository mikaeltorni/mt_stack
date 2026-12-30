"""Apply one real component from each desktop owner's interactive menu."""
import os
from pathlib import Path
import pty
import select
import signal
import subprocess
import sys
import time

assert os.environ.get('MT_STACK_VM_TEST') == '1', 'Run only inside the disposable test VM'
root = Path(__file__).resolve().parents[1]
owners = {'linux_automatic_window_tiling': 'per_app_widths',
          'linux_taskbar_window_count': 'badge_position', 'linux_taskbar_monitor': 'rm_refresh_interval'}
# The disposable guest uses the owners' stock settings.
settings = {
    'per_app_widths': ('automatic-window-tiling@local', 'automatic-window-tiling',
                       'application-preferred-widths', "['kitty:1000']", "['kitty:1300']"),
    'badge_position': ('workspace-window-count@local', 'workspace-window-count',
                       'badge-position', "'top-left'", "'bottom-right'"),
    'rm_refresh_interval': ('Resource_Monitor@Ory0n', 'resource-monitor', 'refreshtime', '2.0', '0.5'),
}
environment = dict(os.environ, TERM='xterm-256color')


def apply_menu(owner, component):
    """Apply one component through its interactive hub menu.

    Parameters: owner - installer repository name; component - component ID.
    Returns: None.
    """
    print(f"owner={owner} component={component}", file=sys.stderr)
    master, slave = pty.openpty()
    try:
        process = subprocess.Popen(
            ['bash', str(root/'install.sh'), '--offline', '--configure', owner],
            stdin=slave, stdout=slave, stderr=slave, env=environment, start_new_session=True,
        )
    except OSError:
        os.close(master)
        raise
    finally:
        os.close(slave)
    data = b''
    applied = discarded = uninstall_answered = False
    deadline = time.monotonic()+60
    try:
        while time.monotonic()<deadline and process.poll() is None:
            if select.select([master], [], [], 0.2)[0]:
                try:
                    data += os.read(master, 65536)
                except OSError:
                    break
            if not applied:
                if owner == 'linux_taskbar_window_count' and b'IDs to install or reconfigure' in data:
                    os.write(master, component.encode()+b'\n')
                    applied = True
                elif b'[enter] apply' in data:
                    os.write(master, (b'\x1b[B' if owner == 'linux_automatic_window_tiling' else b'')+b' \n')
                    applied = True
            if owner == 'linux_taskbar_window_count' and not uninstall_answered and b'IDs to uninstall' in data:
                os.write(master, b'\n')
                uninstall_answered = True
            if not discarded and b'Choice [1/2/3]' in data:
                os.write(master, b'3\n')
                discarded = True
        process.wait(timeout=5)
        while select.select([master], [], [], 0)[0]:
            try:
                data += os.read(master, 65536)
            except OSError:
                break
        assert applied and process.returncode == 0, (owner, process.returncode, data.decode(errors='replace'))
        assert b'Installing component:' in data and ('('+component+')').encode() in data, (owner, data.decode(errors='replace'))
    finally:
        try:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
        finally:
            os.close(master)
    print(None, file=sys.stderr)


def check_transition(owner, component):
    """Verify one menu changes a seeded value and restore its original setting.

    Parameters: owner - installer repository name; component - component ID.
    Returns: None.
    """
    print(f"owner={owner} component={component}", file=sys.stderr)
    uuid, schema, key, seed, expected = settings[component]
    schemas = Path.home()/'.local/share/gnome-shell/extensions'/uuid/'schemas'
    schema_id = 'org.gnome.shell.extensions.'+schema
    command = ['gsettings', '--schemadir', schemas]
    readback = [*command, 'get', schema_id, key]
    # The effective value alone cannot tell an unset key from an explicit default.
    stored_value = ['dconf', 'read', f'/org/gnome/shell/extensions/{schema}/{key}']
    original = subprocess.check_output(stored_value, text=True, timeout=10).strip()
    original_effective = subprocess.check_output(readback, text=True, timeout=10).strip()
    try:
        subprocess.run([*command, 'set', schema_id, key, seed], check=True, timeout=10)
        actual = subprocess.check_output(readback, text=True, timeout=10).strip()
        assert actual == seed and actual != expected, (
            f"{owner}: seed readback for {key} expected {seed}, got {actual}"
        )
        apply_menu(owner, component)
        actual = subprocess.check_output(readback, text=True, timeout=10).strip()
        assert actual == expected, (
            f"{owner}: menu readback for {key} expected {expected}, got {actual}"
        )
    finally:
        if original:
            subprocess.run([*command, 'set', schema_id, key, original], check=True, timeout=10)
        else:
            subprocess.run([*command, 'reset', schema_id, key], check=True, timeout=10)
        restored = subprocess.check_output(stored_value, text=True, timeout=10).strip()
        restored_effective = subprocess.check_output(readback, text=True, timeout=10).strip()
        assert (restored, restored_effective) == (original, original_effective), (
            f"{owner}: failed to restore {key}", restored, restored_effective
        )
    print(f'PASS: {owner} menu applies {component} through the hub')
    print(None, file=sys.stderr)


for owner, component in owners.items():
    check_transition(owner, component)
