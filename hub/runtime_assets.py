"""Inspect installed prerequisite files without importing user code."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys

from hub import diagnostics


def provides_api(path, functions, classes=()):
    """Check that the installed Python source defines the consumer's API.
    Parameters: path - installed source file; functions - required functions; classes - required classes.
    Returns: whether all declarations are present in valid Python.
    """
    if diagnostics.verbose:
        print(f'path={path!r} functions={functions!r} classes={classes!r}', file=sys.stderr)
    result = False
    if path.is_file():
        try:
            source = path.read_bytes()
            body = ast.parse(source).body
            compile(source, str(path), 'exec')
            result = (set(functions) <= {node.name for node in body if isinstance(node, ast.FunctionDef)}
                      and set(classes) <= {node.name for node in body if isinstance(node, ast.ClassDef)})
            if any(isinstance(node, ast.ImportFrom) and node.module == 'acc_logging_utils' for node in body):
                result = result and path.name == 'worktree_behind.py' and provides_api(
                    path.with_name('acc_logging_utils.py'), ('get_logger', 'log_call'))
        except (OSError, SyntaxError, ValueError, RecursionError):
            pass
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def monitor_ready(directory):
    """Check the extension identity, code and locally compiled schema.
    Parameters: directory - installed extension directory.
    Returns: whether the monitor extension and its own schema are available.
    """
    if diagnostics.verbose:
        print(f'directory={directory!r}', file=sys.stderr)
    schema = 'org.gnome.shell.extensions.monitor-window-hotkeys'
    result = False
    try:
        metadata = json.loads((directory / 'metadata.json').read_text())
        script = directory / 'extension.js'
        if (isinstance(metadata, dict) and metadata.get('uuid') == directory.name
                and metadata.get('settings-schema') == schema and script.is_file()
                and script.read_bytes().strip()):
            probe = subprocess.run(
                ['gsettings', '--schemadir', str(directory / 'schemas'), 'list-schemas'],
                env=dict(os.environ, XDG_DATA_DIRS=str(directory), GSETTINGS_SCHEMA_DIR=str(directory / 'schemas'),
                         GSETTINGS_BACKEND='memory'), capture_output=True, text=True, timeout=5)
            result = probe.returncode == 0 and schema in probe.stdout.splitlines()
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError):
        pass
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def runtime_files_ready(key, files):
    """Verify a profile's file prerequisites against their consumer contracts.
    Parameters: key - prerequisite component ID; files - home-relative runtime paths.
    Returns: whether the installed files satisfy that component.
    """
    if diagnostics.verbose:
        print(f'key={key!r} files={files!r}', file=sys.stderr)
    paths = [Path.home() / file for file in files]
    result = bool(paths) and all(path.is_file() for path in paths)
    if result and key == 'token_counter':
        result = os.access(paths[0], os.X_OK) and provides_api(paths[0], ('read_rollout', 'commit_activity'))
    elif result and key == 'monitor_window_hotkeys':
        result = monitor_ready(paths[0].parent)
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result
