"""Reject component options that a query mode would otherwise silently ignore."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)/'absent-projects'
    for mode in (['--list'], ['--check'], ['--list-components', 'linux_codex_claude_code_setup'],
                 ['--configure', 'codex']):
        for ordering in (mode+['--components', 'unused'], ['--components', 'unused']+mode):
            result = subprocess.run(['bash', str(root/'install.sh'), '--projects-dir', str(projects),
                                     '--offline', *ordering], text=True, capture_output=True, timeout=10)
            assert result.returncode == 2, (ordering, result.stdout, result.stderr)
            assert '--components requires an installation selection' in result.stderr, (ordering, result.stderr)
            assert not projects.exists(), ordering
    for mode in (['--default'], ['--select', 'linux_codex_claude_code_setup']):
        result = subprocess.run(['bash', str(root/'install.sh'), '--projects-dir', str(projects),
                                 '--dry-run', *mode, '--components', 'skill-ssh-vm'],
                                text=True, capture_output=True, timeout=10)
        assert result.returncode == 0 and '--select skill-ssh-vm' in result.stdout, (mode, result.stdout, result.stderr)
        assert not projects.exists(), mode
print('PASS: query modes reject ignored components; installation selections retain component routing')

with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)/'absent-projects'
    command = ['bash', str(root/'install.sh'), '--projects-dir', str(projects)]
    for mode in (['--list'], ['--check'], ['--workstation','--fetch','--default','--dry-run'],
                 ['--export-selection','--dry-run'], ['--detect','--dry-run']):
        quiet, traced = [subprocess.run(command + mode + extra, capture_output=True, text=True, timeout=10)
                         for extra in ([], ['--verbose'])]
        assert quiet.returncode == traced.returncode == 0, mode
        assert quiet.stdout == traced.stdout and 'manifest=' in traced.stderr, mode
        assert 'manifest=' not in quiet.stderr and 'PosixPath(' not in quiet.stderr, mode
        if mode[0] in ('--list', '--check'):
            assert not quiet.stderr, mode
        assert not projects.exists()
print('PASS: verbose diagnostics preserve quiet installer output and query formats')

with tempfile.TemporaryDirectory(prefix='stack routes ') as directory:
    projects = Path(directory)/'missing'
    tools = Path(directory)/'tools'
    tools.mkdir()
    for executable in ('bash','dirname','git','python3'):
        (tools/executable).symlink_to('/usr/bin/'+executable)
    env = dict(PATH=str(tools), HOME=directory)
    for profile in ([], ['--workstation','--fetch']):
        command = ['bash', str(root/'install.sh'), '--projects-dir', str(projects), '--dry-run', *profile, '--select']
        result = subprocess.run(command+['linux_codex_claude_code_setup','--components','cline_cli'],
                                env=env, text=True, capture_output=True, timeout=10)
        assert result.returncode == 0 and result.stdout.count('--select nodejs') == 1, result.stdout
        assert result.stdout.index('--select nodejs') < result.stdout.index('--select cline_cli')
        for overrides, expected in (({}, projects/'linux_agent_command_center'),
                                    ({'AGENT_COMMAND_CENTER_DIR':'legacy'}, 'legacy'),
                                    ({'ACC_DIR':'chosen','AGENT_COMMAND_CENTER_DIR':'legacy'}, 'chosen')):
            result = subprocess.run(command+['linux_keyboard_workflows'], env={**env, **overrides},
                                    text=True, capture_output=True, timeout=10)
            assert result.returncode == 0, result.stderr
            for key in ('ACC_DIR','AGENT_COMMAND_CENTER_DIR'):
                assert f'{key}={expected}' in result.stdout, result.stdout
        assert not projects.exists()
print('PASS: both profiles prepare Node for Cline and pass the same ACC checkout to Keyboard Workflows')

with tempfile.TemporaryDirectory() as directory:
    projects = Path(directory)/'empty'
    owner = 'linux_window_selection_indicator'
    cmd = ['bash', str(root/'install.sh'), '--projects-dir', str(projects), '--workstation','--fetch','--dry-run']
    for args, code, notice in (
        (['--select',owner,'--components','made_up_id'],0,'unverified'),
        (['--uninstall',owner],2,'cannot determine installed components'),
        (['--reconfigure',owner],2,'cannot determine installed components'),
        (['--detect'],0,'25 unavailable'),
        (['--export-selection'],0,'25 unavailable'),
        (['--all'],0,'encrypted_volume'),
    ):
        result = subprocess.run(cmd+args, text=True, capture_output=True, timeout=10)
        assert result.returncode == code and notice in result.stderr, (args,result.stderr)
        assert 'PosixPath' not in result.stderr and not projects.exists()
print('PASS: incomplete previews and bulk provisioning are clearly identified')
