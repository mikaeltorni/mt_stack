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


def install_counter(counter):
    """Provide the executable API used by ACC in an isolated home.
    Parameters: counter - target Python script.
    Returns: None.
    """
    print(f'counter={counter!r}', file=sys.stderr)
    counter.write_text('def read_rollout(path): ...\ndef commit_activity(projects, now): ...\n')
    counter.chmod(0o755)
    print(None, file=sys.stderr)


ACC_INSTALL = r"""
if test "${PWD##*/}" = linux_agent_command_center && test "${HUB_STALE_ACC:-}" != yes && test "$1" != --uninstall; then
    mkdir -p "$HOME/.local/bin"
    printf 'raise RuntimeError("never import")\ndef compute_behind_count(path): ...\nclass WorktreeBehindCache: ...\n' > "$HOME/.local/bin/worktree_behind.py"
fi
"""
