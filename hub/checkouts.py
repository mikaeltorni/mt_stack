"""Locate, verify and clone the external owner checkouts."""
import os
import shlex
import subprocess
import sys

from hub import diagnostics
import tempfile
from pathlib import Path

from hub.profile import ACC_OWNER, ROOT, owner_source

FORMER_OWNER_NAMES = {
    ACC_OWNER: 'agent_command_center',
    'linux_coding_agents_status_bar': 'claude_code_status_bar',
}


def require_external_path(path):
    """Require checkout storage outside both the task and live hub.
    Parameters: path - resolved checkout directory or parent path.
    Returns: the accepted external path.
    """
    if diagnostics.verbose:
        print(f'path={path!r}', file=sys.stderr)
    common = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', '--git-common-dir'], text=True).strip()
    live = (ROOT / common).resolve().parent
    if any(path == hub or hub in path.parents for hub in (ROOT, live)):
        raise ValueError('linked repositories must be outside mt_stack')
    if diagnostics.verbose:
        print(path, file=sys.stderr)
    return path


def owner_checkout_path(projects, name):
    """Choose the canonical checkout path or an existing checkout of a renamed owner.

    Parameters: projects - parent for owner checkouts; name - canonical owner name.
    Returns: the canonical path or the existing former directory when appropriate.
    """
    if diagnostics.verbose:
        print(f'projects={projects!r} name={name!r}', file=sys.stderr)
    result = projects / name
    former = FORMER_OWNER_NAMES.get(name)
    if former and not result.exists() and (projects / former).exists():
        result = projects / former
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def require_checkout(checkout, row):
    """Require a genuine external checkout of the registered owner.
    Parameters: checkout - resolved checkout path; row - repository record.
    Returns: the accepted checkout path.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r}, row={row["name"]!r}', file=sys.stderr)
    require_external_path(checkout)
    top = subprocess.check_output(['git', '-C', str(checkout), 'rev-parse', '--show-toplevel'], text=True).strip()
    remote = subprocess.check_output(['git', '-C', str(checkout), 'config', '--get', 'remote.origin.url'], text=True).strip()
    expected = row['source']
    sources = [expected]
    former = FORMER_OWNER_NAMES.get(row['name'])
    if former:
        sources.append(owner_source(former))
    aliases = {url for source in sources for url in
               (source, source + '.git', source.replace('https://github.com/', 'git@github.com:') + '.git')}
    if Path(top).resolve() != checkout or remote not in aliases:
        raise ValueError(f"{row['name']}: existing path is not its registered Git checkout")
    if row.get('kind') != 'metadata' and not (checkout / row['installer']).is_file():
        raise ValueError(f"{row['name']}: owner {row['installer']} is missing from the checkout")
    if diagnostics.verbose:
        print(checkout, file=sys.stderr)
    return checkout


def validate_missing_checkout(checkout, offline):
    """Reject a missing owner when the caller forbids cloning.

    Parameters: checkout - resolved absent owner path; offline - forbid network cloning.
    Returns: None when the requested missing checkout may be cloned or previewed.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} offline={offline!r}', file=sys.stderr)
    if offline:
        raise ValueError(f'{checkout.name}: checkout missing in offline mode')
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def ensure_checkout(row, projects, offline, dry_run, compact=False):
    """Clone an eligible missing owner or reuse a validated checkout unchanged.
    Parameters: row - owner metadata; projects - external parent; offline - reject missing owners; dry_run - preview without writes; compact - omit routine aggregate query clone messages.
    Returns: the accepted or previewed checkout path.
    """
    if diagnostics.verbose:
        print(f'row={row["name"]!r}, projects={projects!r}, offline={offline!r}, dry_run={dry_run!r}, compact={compact!r}', file=sys.stderr)
    projects = require_external_path(projects)
    checkout = require_external_path(owner_checkout_path(projects, row['name']).resolve())
    if checkout.exists():
        require_checkout(checkout, row)
    else:
        validate_missing_checkout(checkout, offline)
        if row['kind'] == 'local':
            command = ['git', 'clone', '--single-branch', '--', row['source'] + '.git']
        else:
            command = ['git', '-c', 'credential.helper=', 'clone', '--single-branch', '--branch', row['branch'], '--', row['source'] + '.git']
        if compact:
            command.insert(command.index('clone') + 1, '--quiet')
        else:
            print(shlex.join([*command, str(checkout)]), file=sys.stdout if dry_run else sys.stderr)
        if not dry_run:
            projects.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.mt-stack-clone-', dir=projects) as temporary:
                staged = Path(temporary)/row['name']
                subprocess.run([*command, str(staged)], check=True, env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
                staged.rename(checkout)
            require_checkout(checkout, row)
    if diagnostics.verbose:
        print(checkout, file=sys.stderr)
    return checkout
