"""Exercise mixed menu requests with a working intermediate runtime."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stack

base = 'linux_installations_setup'
agent = 'linux_codex_claude_code_setup'
status = 'linux_coding_agents_status_bar'
for profile in ([], ['--workstation']):
    for owner, component, conflict in (
        (base, 'nodejs', True), (agent, 'cline_cli', True), (base, 'git', False),
    ):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            binary = home/'.local/bin/cline'
            binary.parent.mkdir(parents=True)
            binary.write_text('#!/bin/sh\necho 3.0.76\n')
            binary.chmod(0o755)
            rows = {row['name']: row for row in stack.load_manifest(bool(profile), home, True)}
            actions = [(home/owner, 'uninstall', (component,), rows[owner]),
                       (home/status, 'install', ('cline_tui',), rows[status])]
            errors = io.StringIO()
            with patch.dict(os.environ, HOME=directory), patch.object(stack, 'choose_repositories', return_value=actions), \
                    patch.object(stack, 'run_owner_installer') as run, contextlib.redirect_stderr(errors):
                code = stack.main(['--menu', '--offline', '--projects-dir', directory, *profile])
            if conflict:
                assert code == 2 and 'cannot remove' in errors.getvalue() and component in errors.getvalue(), (profile, component, errors.getvalue())
                run.assert_not_called()
            else:
                assert code == 0, errors.getvalue()
                assert [call.args[0][-2:] for call in run.call_args_list] == [
                    ['--uninstall', 'git'], ['--select', 'cline_tui'],
                ], run.call_args_list
print('PASS: mixed plans preserve direct and transitive prerequisites and allow unrelated removal')
