"""Run a nested setting prompt from the hub's private menu snapshot."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

from hub import diagnostics
from hub.owners import run_owner_installer


if __name__ == '__main__':
    request, repo, component, dry_run = sys.argv[1:]
    diagnostics.verbose = os.environ.get('MT_STACK_VERBOSE') == '1'
    snapshot = json.loads(Path(request).read_text())
    owner = next(row for row in snapshot if row['name'] == repo)
    item = next(record for record in owner['components'] if record['name'] == component)
    command = item['configure_command']
    if dry_run == '1':
        print(shlex.join(command))
    else:
        try:
            run_owner_installer(command, Path(owner['checkout']))
        except subprocess.CalledProcessError as error:
            sys.exit(error.returncode)
