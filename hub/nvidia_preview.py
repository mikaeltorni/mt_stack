"""Report whether the ACC NVIDIA purge paths pass preview checks."""
import os
from pathlib import Path
import stat
import subprocess
import sys

from hub import diagnostics


def preview_nvidia_purge():
    """Describe the ACC purge paths using the current account and filesystem.
    Parameters: none.
    Returns: a status message for a requested purge.
    """
    if diagnostics.verbose:
        print('parameters=none', file=sys.stderr)
    try:
        # ACC resolves the target's passwd home even when HOME differs.
        user = os.environ.get('SUDO_USER') or os.environ.get('USER')
        entry = subprocess.run(['getent', '--', 'passwd', user or ''],
                               check=True, capture_output=True, text=True, timeout=5)
        home = entry.stdout.splitlines()[0].split(':')[5]
        result = validate_preview_paths(home)
    except (OSError, subprocess.SubprocessError, IndexError, UnicodeError):
        result = 'purge eligibility could not be verified at preview time.'
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def validate_preview_paths(home):
    """Check the dedicated ACC purge paths without following final symlinks.
    Parameters: home - target account home as returned by the account database.
    Returns: the eligibility message for both default paths.
    """
    if diagnostics.verbose:
        print(f'home={home!r}', file=sys.stderr)
    defaults = ((f'{home}/.codex-nvidia', 'NVIDIA_CODEX_HOME'),
                (f'{home}/.local/codex-nvidia', 'NVIDIA_CODEX_NPM_PREFIX'))
    if not home.startswith('/') or home == '/' or any(
        (os.environ.get(name) or path) != path for path, name in defaults
    ):
        result = 'purge refused outside the default directories.'
    else:
        paths = (Path(home), Path(home) / '.local', *(Path(path) for path, _ in defaults))
        for path in paths:
            try:
                mode = path.lstat().st_mode
            except FileNotFoundError:
                if path == paths[0]:
                    result = 'purge eligibility could not be verified because the target home is missing.'
                    break
                continue
            if not stat.S_ISDIR(mode):
                result = f'purge refused for non-directory or symlink {str(path)!r}.'
                break
        else:
            targets = ' and '.join(repr(path) for path, _ in defaults)
            result = f'purge permitted at preview time for {targets} if present. ACC rechecks during removal.'
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result
