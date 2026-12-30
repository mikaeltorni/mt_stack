"""Compare real shared terminal selections with exact programmatic installation."""
import json
import os
from pathlib import Path
import pty
import select
import subprocess
import tempfile
import time

from owner_fixtures import DETECT_CATALOG, ACC_INSTALL, init_owner, install_counter

ROOT = Path(__file__).resolve().parents[1]


def wait_for(master, process, needle, output):
    """Read terminal output until the requested menu text appears.

    Parameters: master - PTY reader; process - fixture child; needle - expected bytes; output - prior terminal bytes.
    Returns: accumulated terminal bytes after the expected text arrives.
    """
    print(f'master={master} process={process!r} needle={needle!r} output={output!r}')
    deadline = time.monotonic() + 8
    while needle not in output and process.poll() is None and time.monotonic() < deadline:
        if select.select([master], [], [], .1)[0]:
            try:
                output += os.read(master, 65536)
            except OSError:
                break
    assert needle in output, (needle, output.decode(errors='replace'))
    print(output)
    return output


def run_menu(projects, env, steps, extra=()):
    """Drive a real multi-selection terminal without installing desktop software.

    Parameters: projects - isolated registered owners; env - fixture state; steps - expected text and input pairs; extra - additional public installer options.
    Returns: the completed child exit status and terminal output.
    """
    print(f'projects={projects} env={env!r} steps={steps!r} extra={extra!r}')
    master, slave = pty.openpty()
    selector = () if '--configure' in extra else ('--menu',)
    process = subprocess.Popen(['bash', str(ROOT/'install.sh'), *selector, '--offline', '--projects-dir', str(projects), *extra], stdin=slave, stdout=slave, stderr=slave, env=env)
    os.close(slave)
    output = b''
    try:
        for expected, keys in steps:
            output = wait_for(master, process, expected, b'')
            os.write(master, keys)
        deadline = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < deadline:
            if select.select([master], [], [], .1)[0]:
                try:
                    output += os.read(master, 65536)
                except OSError:
                    break
        process.wait(timeout=2)
        result = process.returncode, output
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
        os.close(master)
    print(result)
    return result


with tempfile.TemporaryDirectory(prefix='stack menu ') as directory:
    temporary = Path(directory)
    projects = temporary / 'projects'
    projects.mkdir()
    manifest = json.loads((ROOT/'repositories.json').read_text())
    for row in manifest:
        owner = projects / row['name']
        init_owner(owner, row['source'])
        (owner/'install.sh').write_text('''#!/bin/bash
set -eu
owner=$(basename "$PWD")
case "${1:-}" in
 --list-components)
   if [[ "$owner" == linux_codex_claude_code_setup ]]; then
     printf 'skill-ssh-vm\\tAlpha component\\toff\\nbeta\\tBeta component\\ton\\n'
     printf 'dispatch-skill-github-seo\\tSEO\\toff\\ndispatch-skill-github-portfolio-scan\\tPortfolio\\toff\\n'
   else
     printf 'alpha\\tAlpha component\\ton\\nbeta\\tBeta component\\toff\\n'
   fi ;;
 --detect) if [[ "$owner" == codex ]]; then printf 'alpha\\t0\\nbeta\\t0\\n'; else
''' + DETECT_CATALOG + '''    fi ;;
 --list-configurable-components)
   if [[ "$owner" == codex && -n ${QUERY_ERROR:-} ]]; then
     echo "$QUERY_ERROR" >&2
     exit 2
   fi
   printf 'beta\\n' ;;
 --list-select-configure-components) if [[ "$owner" == codex ]]; then printf 'beta\\n'; fi ;;
 --list-component-config-values) if [[ "$owner" == codex ]]; then printf 'beta\\tSaved setting\\n'; fi ;;
 --configure-component)
   [[ "$2" == beta && ${INSTALLER_NO_REBOOT:-} == 1 && ${ISC_NO_REBOOT:-} == 1 ]]
   if [[ "$owner" == linux_codex_claude_code_setup ]]; then
     [[ "$PROGRAMMING_PROMPTS_DIR" == "${PWD%/*}/programming_prompts" ]]
   fi
   printf '%s:beta\\n' "$(basename "$PWD")" >> "$HUB_CONFIG_CALLS"; printf 'Configured beta\\n' ;;
 --select) printf '%s:%s:%s\\n' "$(basename "$PWD")" "$1" "$2" >> "$HUB_CALLS" ;;
 --default) printf '%s:--select:alpha\\n' "$(basename "$PWD")" >> "$HUB_CALLS" ;;
 *) printf 'unexpected fixture action: %s\\n' "$*" >&2; exit 91 ;;
esac
''')
    calls = temporary / 'calls'
    env = dict(PATH=os.environ['PATH'], USER=os.environ.get('USER','mk'), HOME=str(temporary/'home'), HUB_CALLS=str(calls), HUB_CONFIG_CALLS=str(temporary/'configured'), TERM='xterm', LANG='C.UTF-8')
    flag = '--list-configurable-components'
    usage = ('usage: install_fork.py [--home HOME]\n'
             '                       [--help | --list-components | --export-selection | --detect | '
             '--default | --all | --select COMPONENTS | --reconfigure COMPONENTS | --uninstall COMPONENTS]\n')
    error = 'install_fork.py: error: unrecognized arguments: '
    for diagnostic in ('configuration unavailable', 'unknown option: --other',
                       usage + error + '--other', usage + error + flag + ' --extra',
                       'configuration unavailable\n' + usage + error + flag):
        code, output = run_menu(projects, dict(env, QUERY_ERROR=diagnostic), [])
        assert code == 2 and diagnostic.splitlines()[-1].encode() in output and not calls.exists(), (diagnostic, output)
    for diagnostic in (f'unknown option: {flag}', usage + error + flag):
        code, output = run_menu(projects, dict(env, QUERY_ERROR=diagnostic),
                                [(b'Installation Components', b'q')])
        assert code == 0 and not calls.exists(), (diagnostic, output)
    # First owner: deselect alpha and select beta. Second owner: select alpha.
    code, output = run_menu(projects, env, [
        (b'Installation Components', b'\x1b[B\x1b[C'),
        (b'Alpha component', b' \x1b[B '),
        (b'Beta component', b'\x1b[D'),
        (b'Installation Components', b'\x1b[B \x1b[C'),
        (b'Alpha component', b'\x1b[D'),
        (b'Installation Components', b'\r'),
    ])
    assert code == 0, output
    first_selection = 'beta,dispatch-skill-github-seo,dispatch-skill-github-portfolio-scan'
    expected = f'linux_codex_claude_code_setup:--select:{first_selection}\ncodex:--select:alpha\n'
    assert calls.read_text() == expected, calls.read_text()
    calls.unlink()
    result = subprocess.run(['bash', str(ROOT/'install.sh'), '--offline', '--projects-dir', str(projects), '--select', 'linux_codex_claude_code_setup,codex', '--components', f'linux_codex_claude_code_setup={first_selection}', '--components', 'codex=alpha'], env=env, text=True, capture_output=True)
    assert result.returncode == 0 and calls.read_text() == expected, (result.stdout, result.stderr)
    before = calls.read_bytes()
    result = subprocess.run(['bash', str(ROOT/'install.sh'), '--offline', '--projects-dir', str(projects), '--select', 'linux_codex_claude_code_setup,codex', '--components', 'linux_codex_claude_code_setup=skill-ssh-vm', '--components', 'codex=unknown'], env=env, text=True, capture_output=True)
    assert result.returncode == 2 and calls.read_bytes() == before, (result.stdout, result.stderr)
    for assignment in (
        ['--components','linux_codex_claude_code_setup=alpha','--components','linux_codex_claude_code_setup=beta'],
        ['--components','linux_codex_claude_code_setup=alpha,alpha'],
        ['--components','missing=alpha'],
        ['--components','=alpha'],
        ['--components','alpha'],
    ):
        result = subprocess.run(['bash',str(ROOT/'install.sh'),'--offline','--projects-dir',str(projects),'--select','linux_codex_claude_code_setup,codex',*assignment],env=env,text=True,capture_output=True)
        assert result.returncode == 2 and calls.read_bytes() == before,(assignment,result.stdout,result.stderr)
    code, output = run_menu(projects, env, [
        (b'Installation Components', b'\x1b[B\x1b[C'),
        (b'Alpha component', b'\x1b[B\x1b[C'),
        (b'Configured beta', b'\x1b[D'),
        (b'Installation Components', b'q'),
    ])
    assert code == 0 and calls.read_bytes() == before, output
    configured = temporary / 'configured'
    assert configured.read_text() == 'linux_codex_claude_code_setup:beta\n'
    configured.unlink()
    code, output = run_menu(projects, env, [
        (b'Installation Components', b'\x1b[B\x1b[B \x1b[C'),
        (b'[Saved setting]', b'\x1b[B '),
        (b'Configured beta', b'\x1b[D'),
        (b'Installation Components', b'q'),
    ])
    assert code == 0 and configured.read_text() == 'codex:beta\n' and calls.read_bytes() == before, output
    configured.unlink()
    for keys, expected_preview in (
        (b'\x1b[B\x1b[C', b'PROGRAMMING_PROMPTS_DIR='),
        (b' \x1b[C', b'sudo -- env INSTALLER_NO_REBOOT=1 ISC_NO_REBOOT=1'),
    ):
        code, output = run_menu(projects, env, [
            (b'Installation Components', keys),
            (b'Alpha component', b'\x1b[B\x1b[C'),
            (expected_preview, b'\x1b[D'),
            (b'Installation Components', b'q'),
        ], ('--dry-run',))
        assert code == 0 and not configured.exists() and calls.read_bytes() == before, output
    code, output = run_menu(projects, env, [(b'Installation Components', b'\x1b[B \r')])
    assert code == 0 and calls.read_bytes() == before, output
    code, output = run_menu(projects, env, [(b'Installation Components', b'q')])
    assert code == 0 and calls.read_bytes() == before, output
print('PASS: shared nested multi-selection, exact multi-owner CLI parity, cancellation and whole-plan validation')

with tempfile.TemporaryDirectory(prefix='stack agent menu ') as directory:
    temporary = Path(directory)
    projects = temporary / 'projects'
    calls = temporary / 'calls'
    config = json.loads((ROOT / 'workstation.json').read_text())
    default_count = 0
    for row in config:
        components = row['default_components']
        if components:
            default_count += 1
        elif row['name'] not in ('linux_codex_claude_code_setup', 'linux_agent_command_center', 'linux_keyboard_workflows'):
            continue
        name = row['name']
        owner = projects / name
        init_owner(owner, f'https://github.com/mikaeltorni/{name}')
        metadata = ''.join(f'{component}\t{component}\ton\n' for component in (components or ['optional']))
        (owner / 'install.sh').write_text(
            '#!/bin/sh\ncase "$1" in\n'
            f'--list-components) printf %s "{metadata}" ;;\n'
            '--detect) if [ "${PWD##*/}" = linux_agent_command_center ]; then installed_ids="optional"; fi' + DETECT_CATALOG + ' ;;\n'
            '--list-configurable-components) : ;;\n'
            '--default|--select|--uninstall)' + ACC_INSTALL + 'printf "%s:%s\n" "${PWD##*/}" "$*" >> "$HUB_CALLS" ;;\n'
            'esac\n'
        )
    prompts = projects / 'programming_prompts'
    init_owner(prompts, 'https://github.com/mikaeltorni/programming_prompts')
    (prompts / 'scripts').mkdir()
    (prompts / 'scripts/global_instructions.py').touch()
    (prompts / 'install.sh').write_text('#!/bin/sh\ncase "$1" in --list-components) printf "prompts\\tprompts\\ton\\n";; --detect)' + DETECT_CATALOG + ';; esac\n')
    bin_dir = temporary / 'bin'
    bin_dir.mkdir()
    for tool, version in (('node', 'v22.1.0'), ('npm', '10.0.0')):
        executable = bin_dir / tool
        executable.write_text(f'#!/bin/sh\nprintf "{version}\\n"\n')
        executable.chmod(0o755)
    env = dict(PATH=str(bin_dir) + os.pathsep + os.environ['PATH'], USER=os.environ.get('USER', 'mk'), HOME=str(temporary / 'home'),
               HUB_CALLS=str(calls), TERM='xterm', LANG='C.UTF-8')
    counter = temporary/'home'/'.local/bin/linux_codex_token_counter.py'
    counter.parent.mkdir(parents=True, exist_ok=True)
    install_counter(counter)
    code, output = run_menu(projects, env, [
        (b'Installation Components', b' \x1b[B' * default_count + b'\x1b[B' * 2 + b' \r'),
    ], ('--workstation',))
    assert code == 0, output
    assert calls.read_text().splitlines() == [
        'linux_agent_command_center:--default',
        'linux_keyboard_workflows:--select optional',
    ], calls.read_text()
    calls.unlink()
    for core_ready in (True, False):
        if not core_ready:
            (counter.parent / 'worktree_behind.py').unlink()
        calls.unlink(missing_ok=True)
        code, output = run_menu(projects, env, [
            (b'Installation Components', b' \x1b[B' * default_count + b'\x1b[B \x1b[C'),
            (b'[u] uninstall', b'u\x1b[D'),
            (b'Installation Components', b'\x1b[B \r'),
        ], ('--workstation',))
        if core_ready:
            assert code == 0, output
            assert calls.read_text().splitlines() == [
                'linux_agent_command_center:--uninstall optional',
                'linux_keyboard_workflows:--select optional',
            ], calls.read_text()
        else:
            assert code == 2 and b'cannot remove' in output and not calls.exists(), output
print('PASS: shared workstation menu applies the ACC prerequisite before Linux Keyboard Workflows')

with tempfile.TemporaryDirectory(prefix='stack prerequisite menu ') as directory:
    sandbox = Path(directory)
    projects = sandbox/'projects'
    calls = sandbox/'calls'
    installed = sandbox/'packages-installed'
    bin_dir = sandbox/'bin'
    bin_dir.mkdir()
    sudo = bin_dir/'sudo'
    sudo.write_text('#!/bin/sh\n[ "$1" = -- ] && shift\nexec "$@"\n')
    sudo.chmod(0o755)
    for name in ('tmux', 'kitty'):
        tool = bin_dir/name
        tool.write_text(f'#!/bin/sh\n[ -f "$HUB_INSTALLED" ] && echo "{name} 3.2.1"\n')
        tool.chmod(0o755)
    defaults = [row for row in json.loads((ROOT/'workstation.json').read_text())
                if row['default_components']]
    for row in defaults:
        owner = projects/row['name']
        init_owner(owner, f'https://github.com/mikaeltorni/{owner.name}')
        records = ''.join(f'{key}\\t{key}\\ton\\n' for key in row['default_components'])
        (owner/'install.sh').write_text(
            '#!/bin/sh\ncase "$1" in\n'
            f'--list-components) printf "{records}" ;;\n'
            '--detect) if [ "${PWD##*/}" = linux_installations_setup ] && [ -f "$HUB_INSTALLED" ]; then installed_ids="tmux terminal"; fi' + DETECT_CATALOG + ' ;;\n'
            '--select) printf "%s:%s\\n" "${PWD##*/}" "$*" >> "$HUB_CALLS"; '
            'if [ "${PWD##*/}" = linux_installations_setup ]; then touch "$HUB_INSTALLED"; fi ;;\n'
            'esac\n'
        )
    env = dict(PATH=str(bin_dir) + ':' + os.environ['PATH'], HOME=str(sandbox/'home'),
               HUB_CALLS=str(calls), HUB_INSTALLED=str(installed), TERM='xterm', LANG='C.UTF-8')
    keys = b'\x1b[B'.join(b'' if row['name'] == 'linux_configuration_setup' else b' '
                          for row in defaults) + b'\r'
    code, output = run_menu(projects, env, [(b'Installation Components', keys)], ('--workstation',))
    assert code == 0, output
    expected = [
        'linux_installations_setup:--select terminal,tmux',
        'linux_configuration_setup:--select clock_calendar,hide_notification_banners,new_window_focus,dark_mode,favorites,terminal_theme,kitty_defaults,tmux_defaults,dash_to_panel',
    ]
    assert calls.read_text().splitlines() == expected, calls.read_text()
    calls.unlink()
    installed.unlink()
    code, output = run_menu(
        projects, env, [(b'Installation Components', b'\r')],
        ('--workstation', '--configure', 'linux_configuration_setup'),
    )
    assert code == 0, output
    assert calls.read_text().splitlines() == expected, calls.read_text()
print('PASS: workstation terminal selection installs only the required Kitty and tmux packages')
print('PASS: single-owner configure uses the same prerequisite plan')
