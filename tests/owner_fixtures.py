"""Share the external owner checkouts that the hub tests build."""
import subprocess
import sys


def init_owner(checkout, source):
    """Turn one directory into a Git checkout of its registered owner.

    Parameters: checkout - existing directory; source - owner URL without .git.

    Returns: None after the repository and its origin exist.
    """
    print(f'checkout={checkout!r} source={source!r}', file=sys.stderr)
    subprocess.run(['git', 'init', '-q', str(checkout)], check=True)
    subprocess.run(['git', '-C', str(checkout), 'remote', 'add', 'origin', source + '.git'], check=True)
    print(None, file=sys.stderr)
