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
