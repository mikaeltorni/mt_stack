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


ACC_CACHE_SOURCE = """raise RuntimeError('never import')
def compute_behind_count(path): ...
class WorktreeBehindCache:
    def __init__(self, *, logger=None, on_update=None): ...
    def prime(self, paths): ...
    def peek(self, path): ...
    def put(self, path, count): ...
"""

ACC_INSTALL = """
if test "${PWD##*/}" = linux_agent_command_center && test "${HUB_STALE_ACC:-}" != yes && test "$1" != --uninstall; then
    mkdir -p "$HOME/.local/bin"
    cat > "$HOME/.local/bin/worktree_behind.py" <<'ACC_CACHE'
""" + ACC_CACHE_SOURCE + """ACC_CACHE
fi
"""


def check_acc_cache(select, environment, installed_acc, calls):
    """Check that the hub replaces obsolete caches and reuses a compatible one.
    Parameters: select - hub selection command; environment - isolated installer configuration;
        installed_acc - installed cache source path; calls - owner dispatch log.
    Returns: None after the dispatch assertions pass.
    """
    print(f'select={select!r} environment=<redacted> installed_acc={installed_acc!r} calls={calls!r}',
          file=sys.stderr)
    cases = (
        ('missing function', ACC_CACHE_SOURCE.replace('def compute_behind_count(path): ...', '')),
        ('names only', 'def compute_behind_count(path): ...\nclass WorktreeBehindCache: ...\n'),
        ('function requires extra keyword', ACC_CACHE_SOURCE.replace('path): ...', 'path, *, extra): ...', 1)),
        ('constructor missing callback', ACC_CACHE_SOURCE.replace(', on_update=None', '')),
        ('constructor keyword is positional-only',
         ACC_CACHE_SOURCE.replace('*, logger=None, on_update=None', 'logger=None, /, *, on_update=None')),
        ('missing prime', ACC_CACHE_SOURCE.replace('    def prime(self, paths): ...', '')),
        ('peek rejects positional path', ACC_CACHE_SOURCE.replace('peek(self, path)', 'peek(self, *, path)')),
        ('put is asynchronous', ACC_CACHE_SOURCE.replace('def put(', 'async def put(')),
        ('put needs another argument', ACC_CACHE_SOURCE.replace('put(self, path, count)', 'put(self, path, count, extra)')),
        ('compatible', ACC_CACHE_SOURCE),
    )
    for label, source in cases:
        installed_acc.write_text(source)
        result = subprocess.run(select + ['linux_keyboard_workflows'], env=environment,
                                text=True, capture_output=True, timeout=10)
        assert result.returncode == 0, (label, result.stderr)
        expected = ['linux_keyboard_workflows no 1 --default']
        if label != 'compatible':
            expected.insert(0, 'linux_agent_command_center no 1 --default')
        assert calls.read_text().splitlines() == expected, (label, calls.read_text())
        calls.unlink()
    print(None, file=sys.stderr)


# Emit a complete state table from a fixture's catalog and its installed ID list.
DETECT_CATALOG = r"""
bash "$0" --list-components | while read -r key rest; do
    case " ${installed_ids:-} " in
        *" $key "*) state=installed ;;
        *) state=absent ;;
    esac
    printf '%s\t%s\n' "$key" "$state"
done
"""
