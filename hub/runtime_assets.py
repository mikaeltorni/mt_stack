"""Inspect installed prerequisite files without importing user code."""
import ast
from inspect import Parameter, Signature
import json
import os
from pathlib import Path
import subprocess
import sys

from hub import diagnostics


def accepts_call(node, positional_count, keywords):
    """Match a synchronous declaration against the consumer's call shape.
    Parameters: node - Python AST declaration; positional_count - number of positional arguments
        including any implicit receiver; keywords - names passed explicitly.
    Returns: whether the declaration can bind the call.
    """
    if diagnostics.verbose:
        print(f'node={getattr(node, "name", None)!r} positional_count={positional_count!r} '
              f'keywords={keywords!r}', file=sys.stderr)
    result = False
    if isinstance(node, ast.FunctionDef):
        args = node.args
        positional = args.posonlyargs + args.args
        required = len(positional) - len(args.defaults)
        parameters = [
            Parameter(arg.arg, Parameter.POSITIONAL_ONLY if index < len(args.posonlyargs)
                      else Parameter.POSITIONAL_OR_KEYWORD,
                      default=Parameter.empty if index < required else None)
            for index, arg in enumerate(positional)
        ]
        if args.vararg:
            parameters.append(Parameter(args.vararg.arg, Parameter.VAR_POSITIONAL))
        parameters.extend(
            Parameter(arg.arg, Parameter.KEYWORD_ONLY, default=Parameter.empty if default is None else None)
            for arg, default in zip(args.kwonlyargs, args.kw_defaults)
        )
        if args.kwarg:
            parameters.append(Parameter(args.kwarg.arg, Parameter.VAR_KEYWORD))
        try:
            Signature(parameters).bind(*([None] * positional_count), **dict.fromkeys(keywords))
            result = True
        except TypeError:
            pass
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def cache_api_ready(declarations):
    """Check the cache's synchronous entry points and call shapes.
    Parameters: declarations - top-level Python declarations indexed by name.
    Returns: whether Keyboard Workflows' calls can be bound.
    """
    if diagnostics.verbose:
        print(f'declarations={tuple(declarations)!r}', file=sys.stderr)
    cache = declarations.get('WorktreeBehindCache')
    result = False
    if isinstance(cache, ast.ClassDef):
        methods = {node.name: node for node in cache.body
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        result = (
            accepts_call(declarations.get('compute_behind_count'), 1, ())
            and accepts_call(methods.get('__init__'), 1, ('logger', 'on_update'))
            and accepts_call(methods.get('prime'), 2, ())
            and accepts_call(methods.get('peek'), 2, ())
            and accepts_call(methods.get('put'), 3, ())
        )
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def provides_api(path, functions=(), *, worktree_cache=False):
    """Check that the installed Python source defines the consumer's API.
    Parameters: path - installed source file; functions - required functions;
        worktree_cache - whether to check the Keyboard Workflows cache call shapes.
    Returns: whether the declarations satisfy the specified requirements in valid Python.
    """
    if diagnostics.verbose:
        print(f'path={path!r} functions={functions!r} worktree_cache={worktree_cache!r}', file=sys.stderr)
    result = False
    if path.is_file():
        try:
            source = path.read_bytes()
            body = ast.parse(source).body
            compile(source, str(path), 'exec')
            declarations = {node.name: node for node in body
                            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
            result = all(isinstance(declarations.get(name), ast.FunctionDef) for name in functions)
            if result and worktree_cache:
                result = cache_api_ready(declarations)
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
