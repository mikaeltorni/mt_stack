"""Verify clone deadlines through the hub command-line entrypoint."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[1]
real_git = shutil.which('git')
assert real_git is not None
shorten_deadline = (
    "import runpy; from hub import checkouts; checkouts.GIT_CLONE_TIMEOUT = 0.3; "
    "runpy.run_path('stack.py', run_name='__main__')"
)
with tempfile.TemporaryDirectory() as directory:
    sandbox = Path(directory)
    git = sandbox / 'git'
    git.write_text(
        '#!/bin/sh\n'
        'for argument do case "$argument" in clone) clone=yes;; esac; done\n'
        'if [ "${clone:-}" = yes ]; then\n'
        '  mkdir -p "$argument"\n'
        '  touch "$CLONE_STARTED"\n'
        '  (sleep 1; touch "$CLONE_CHILD_SURVIVED") &\n'
        '  wait\n'
        '  exit 17\n'
        'fi\n'
        'exec "$REAL_GIT" "$@"\n'
    )
    git.chmod(0o755)
    cases = (
        ('linked', ['--select', 'linux_taskbar_window_count'], 'linux_taskbar_window_count'),
        ('workstation', ['--workstation', '--fetch', '--list-components', 'linux_configuration_setup'],
         'linux_configuration_setup'),
    )
    for profile, arguments, owner in cases:
        projects = sandbox / profile
        started = sandbox / f'{profile}-started'
        survivor = sandbox / f'{profile}-child-survived'
        environment = dict(os.environ, PATH=f'{sandbox}:{os.environ["PATH"]}', REAL_GIT=real_git,
                           CLONE_STARTED=str(started), CLONE_CHILD_SURVIVED=str(survivor))
        result = subprocess.run(
            [sys.executable, '-c', shorten_deadline, '--projects-dir', str(projects), *arguments],
            cwd=root, env=environment, capture_output=True, text=True, timeout=5,
        )
        assert started.exists(), (profile, result.stderr)
        assert result.returncode == 2, (profile, result)
        assert f'{owner}: Git clone timed out after 0.3 seconds' in result.stderr, (profile, result.stderr)
        assert not list(projects.iterdir()), (profile, list(projects.iterdir()))
        time.sleep(1)
        assert not survivor.exists(), (profile, 'clone descendant continued after timeout')

print('PASS: linked and workstation clone timeouts remove staging paths and stop child processes')
