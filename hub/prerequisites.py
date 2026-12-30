"""Order actions so every owner's prerequisites are installed first."""
import os
import re
import shutil
import subprocess
import sys

from hub import diagnostics
from pathlib import Path

from hub.checkouts import ensure_checkout
from hub.owners import read_components, read_owner_states, validate_component_ids
from hub.profile import ACC_INSTALL_CHECKOUTS, ACC_OWNER, owner_source
from hub.runtime_assets import provides_api, runtime_files_ready


def validate_action(action, ids):
    """Require a supported owner action and an explicit tuple for scoped maintenance.

    Parameters: action - converted install/all/reconfigure/uninstall selector; ids - converted component tuple or None.
    Returns: None when the action is well formed.
    """
    if diagnostics.verbose:
        print(f'action={action!r} ids={ids!r}', file=sys.stderr)
    if action not in ('install', 'all', 'reconfigure', 'uninstall') or (action in ('reconfigure', 'uninstall') and ids is None) or (action == 'all' and ids is not None):
        raise ValueError('invalid owner action')
    if action == 'reconfigure' and not ids:
        raise ValueError('--reconfigure requires at least one installed component')
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def require_reconfigurable(checkout, row, records, ids):
    """Confirm explicit reconfiguration targets before expanding dependencies.
    Parameters: checkout - owner path, row - owner metadata, records - component catalog, ids - validated names.
    Returns: None when each component is installed or supports explicit recovery.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r} records={len(records)} ids={ids!r}', file=sys.stderr)
    states = read_owner_states(checkout, row, records)
    for component in ids:
        # The fork documents reconfiguration as recovery after another installer replaces it.
        if (row['name'], component) != ('codex', 'codex_cli') and not states[component]:
            raise ValueError(f"{row['name']}: cannot reconfigure without a confirmed installation: {component}")
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def selected_components(checkout, action, ids, row):
    """Resolve the effective component IDs for an installation action.

    Parameters: checkout - accepted or preview owner path; action - install, all or reconfigure; ids - assigned IDs or None for owner defaults; row - registry metadata.
    Returns: the component IDs that the action would apply.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} action={action!r} ids={ids!r} row={row["name"]!r}', file=sys.stderr)
    if ids is not None:
        result = ids
    elif (checkout / row['installer']).is_file():
        result = tuple(record['name'] for record in read_components(checkout, row)
                       if action == 'all' or record['default'])
    else:
        result = tuple(row.get('default_components') or row.get('requires', {}))
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


_SEMVER = r'[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?'
_CODEX_VERSION = rf'codex-cli {_SEMVER}'
_VERSION_PROBES = {
    'codex': _CODEX_VERSION,
    'qwen': _CODEX_VERSION,
    'openr': _CODEX_VERSION,
    'claude': rf'{_SEMVER} \(Claude Code\)',
    'cline': rf'(?:cline )?{_SEMVER}',
    'grok': rf'grok {_SEMVER}(?: \([0-9a-fA-F]+\))?(?: \[(?:alpha|stable)\])?',
    'opencode': rf'(?:opencode v?)?{_SEMVER}',
    'vibe': rf'vibe {_SEMVER}',
    'node': r'v22\.\d+\.\d+',
    'npm': r'\d+\.\d+\.\d+(?:[-+][\w.-]+)?',
    'tmux': r'tmux (?:next-)?\d+\.\d+.*',
    'kitty': r'kitty \d+\.\d+.*',
}
_MANAGED_BIN_DIRS = {
    'codex': '.local/share/linux_codex_claude_code_setup/npm/bin',
    'cline': '.local/share/linux_codex_claude_code_setup/cline-npm/bin',
    'grok': '.grok/bin',
    'opencode': '.opencode/bin',
    'vibe': '.local/share/uv/tools/mistral-vibe/bin',
}


def command_ready(command, paths):
    """Probe the selected executable without allowing it to wait for input.
    Parameters: command - executable name; paths - search path used by the executable and its children.
    Returns: whether the command reports a usable version within five seconds.
    """
    if diagnostics.verbose:
        print(f'command={command!r} paths={paths!r}', file=sys.stderr)
    managed_dir = _MANAGED_BIN_DIRS.get(command)
    if managed_dir:
        paths += os.pathsep + str(Path.home() / managed_dir)
    executable = shutil.which(command, path=paths)
    result = False
    if executable:
        flag = '-V' if command == 'tmux' else '--version'
        pattern = _VERSION_PROBES[command]
        try:
            probe = subprocess.run([executable, flag], stdin=subprocess.DEVNULL, capture_output=True,
                                   text=True, timeout=5, env=dict(os.environ, PATH=paths))
            result = probe.returncode == 0 and bool(re.fullmatch(pattern, probe.stdout.strip(), re.DOTALL))
        except (OSError, subprocess.SubprocessError, UnicodeError):
            pass
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def installed_runtime(row, required):
    """Find prerequisite executables and installed assets without a source checkout.

    Parameters: row - owner metadata with runtime commands or installed paths; required - required component IDs.
    Returns: required component IDs with the expected executable or assets.
    """
    if diagnostics.verbose:
        print(f'row={row["name"]!r} required={required!r}', file=sys.stderr)
    paths = os.pathsep.join((str(Path.home() / '.local/bin'), os.environ.get('PATH', os.defpath)))
    result = {key for key, command in row.get('runtime_commands', {}).items()
              if key in required and command_ready(command, paths)}
    result.update(key for key, files in row.get('runtime_files', {}).items()
                  if key in required and runtime_files_ready(key, files))
    if (row['name'] == 'linux_installations_setup' and 'nodejs' in required
            and command_ready('node', paths) and command_ready('npm', paths)):
        result.add('nodejs')
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def installed_prerequisites(checkout, row, required):
    """Query the base owner's live installation state for required components.

    Parameters: checkout - accepted or preview owner path; row - base owner metadata; required - required component IDs.
    Returns: required IDs currently installed, with Node.js validated against the active toolchain.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r} required={required!r}', file=sys.stderr)
    result = installed_runtime(row, required)
    if (checkout / row['installer']).is_file():
        records = read_components(checkout, row)
        validate_component_ids(tuple(required), records)
        states = read_owner_states(checkout, row, records)
        reported = required & {key for key, installed in states.items() if installed}
        if row['name'] == 'linux_installations_setup':
            reported.discard('nodejs')
        result.update(reported.difference(row.get('runtime_files', {}), row.get('runtime_commands', {})))
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def validate_prerequisite_removal(owner, removed, required):
    """Reject removal of a base component used by another action in the same request.

    Parameters: owner - base owner name; removed - requested removal IDs; required - required installation IDs.
    Returns: None when no prerequisite would be removed.
    """
    if diagnostics.verbose:
        print(f'owner={owner!r} removed={removed!r} required={required!r}', file=sys.stderr)
    conflicts = removed & required
    if conflicts:
        raise ValueError(f"{owner}: cannot remove required components {', '.join(sorted(conflicts))}")
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def validate_cursor_source(checkout, action, ids, row, dry_run):
    """Check that an offline Cursor skills selection has a local catalog.
    Parameters: checkout - owner path; action - requested operation; ids - selected IDs or defaults; row - owner metadata; dry_run - preview without applying.
    Returns: None after validating or warning about a missing catalog.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} action={action!r} ids={ids!r} row={row["name"]!r} dry_run={dry_run!r}', file=sys.stderr)
    environment = row['environment']
    if (environment['PGS_OFFLINE'] == '1' and action != 'uninstall'
            and 'cursor_skills' in selected_components(checkout, action, ids, row)):
        skills = Path(environment['PGS_PROGRAMMING_PROMPTS_DIR']) / 'skills'
        if not skills.is_absolute():
            skills = checkout / skills
        if not skills.is_dir():
            message = (f'Offline cursor_skills requires {skills}. Prepare programming_prompts '
                       'or set PGS_PROGRAMMING_PROMPTS_DIR to an existing checkout.')
            if not dry_run:
                raise ValueError(message)
            print(message, file=sys.stderr)
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def order_lifecycle_actions(by_owner, manifest):
    """Remove dependents before providers, then apply in profile order.
    Parameters: by_owner - validated actions grouped by owner; manifest - provider-first profile.
    Returns: ordered actions preserving unrelated removal order when possible.
    """
    if diagnostics.verbose:
        print(f'by_owner={len(by_owner)} manifest={len(manifest)}', file=sys.stderr)
    providers = {}
    removals = []
    installs = []
    for row in manifest:
        name = row['name']
        bases = set(row.get('install_requires', ()))
        for pairs in (row.get('setup_requires', ()), *row.get('requires', {}).values()):
            bases.update(owner for owner, _ in pairs)
        providers[name] = bases.union(*(providers[base] for base in bases))
        for step in by_owner.get(name, ()):
            if step[1] == 'uninstall':
                removals.append(step)
            else:
                installs.append(step)
    result = []
    while removals:
        blocked = set().union(*(providers[step[3]['name']] for step in removals))
        ready = next(i for i, step in enumerate(removals) if step[3]['name'] not in blocked)
        result.append(removals.pop(ready))
    result.extend(installs)
    if diagnostics.verbose:
        print(f'actions={len(result)}', file=sys.stderr)
    return result


def plan_required_actions(actions, manifest, projects, offline, dry_run):
    """Include each missing prerequisite once and keep it ahead of its consumers.

    Parameters: actions - accepted actions; manifest - ordered registry; projects - external checkout parent; offline - forbid checkout fetches; dry_run - preview only.
    Returns: ordered actions and the base component IDs to verify after installation.
    """
    if diagnostics.verbose:
        print(f'actions={len(actions)} manifest={len(manifest)} projects={projects!r} offline={offline!r} dry_run={dry_run!r}', file=sys.stderr)
    by_owner = {}
    for action in actions:
        if action[3]['name'] == 'linux_programming_setup':
            validate_cursor_source(*action, dry_run)
        by_owner.setdefault(action[3]['name'], []).append(action)
    required = {}
    protected = {}
    verify = {}
    for row in reversed(manifest):
        name = row['name']
        own = by_owner.get(name, [])
        needed = required.get(name, set())
        dependencies = row.get('requires', {})
        setup_dependencies = row.get('setup_requires', ())
        retained = protected.get(name, set())
        if not needed and not retained and not dependencies and not setup_dependencies:
            continue
        applied = set()
        removed = set()
        for checkout, action, ids, _ in own:
            if action == 'uninstall':
                removed.update(ids)
            else:
                applied.update(selected_components(checkout, action, ids, row))
                for base, prerequisite in setup_dependencies:
                    required.setdefault(base, set()).add(prerequisite)
        validate_prerequisite_removal(name, removed, needed | retained)
        if needed:
            if not own:
                # Recognize existing native commands even when their installer
                # checkout has never been cloned.
                needed = needed - installed_runtime(row, needed)
            if needed:
                checkout = own[0][0] if own else ensure_checkout(row, projects, offline, dry_run)
                missing = needed - installed_prerequisites(checkout, row, needed) - applied
                if missing:
                    install = next((index for index, (_, action, ids, _) in enumerate(own)
                                    if action == 'install' and ids is not None), None)
                    extra = tuple(sorted(missing))
                    if install is None:
                        own.insert(0, (checkout, 'install', extra, row))
                    else:
                        _, _, original, _ = own[install]
                        own[install] = (checkout, 'install', (*original, *extra), row)
                    applied.update(missing)
                    by_owner[name] = own
                if own:
                    verify[name] = needed
        # Reused runtimes still need their dependencies protected from removal.
        # Only components being applied should trigger new setup.
        for component in applied | retained | required.get(name, set()):
            targets = required if component in applied else protected
            for base, prerequisite in dependencies.get(component, ()):
                targets.setdefault(base, set()).add(prerequisite)
    ordered = order_lifecycle_actions(by_owner, manifest)
    result = ordered, verify
    if diagnostics.verbose:
        print(f'actions={len(ordered)} verify={verify!r}', file=sys.stderr)
    return result


def require_installed_prerequisites(checkout, row, required):
    """Stop the plan when an installer completes without providing its prerequisite.

    Parameters: checkout - accepted base owner path; row - base owner metadata; required - base component IDs.
    Returns: None after all required components are detected.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r} required={required!r}', file=sys.stderr)
    missing = required - installed_prerequisites(checkout, row, required)
    if missing:
        raise ValueError(f"{row['name']}: required components still absent: {', '.join(sorted(missing))}")
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def installed_owner_ready(row):
    """Inspect the installed Python API required by Keyboard Workflows.
    Parameters: row - prerequisite owner metadata.
    Returns: whether the module declares a compatible worktree cache API.
    """
    if diagnostics.verbose:
        print(f'row={row["name"]!r}', file=sys.stderr)
    result = provides_api(Path.home() / row['installed_file'], worktree_cache=True)
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def require_owner_files(row, manifest):
    """Check owner prerequisites immediately before applying a dependent.
    Parameters: row - dependent metadata; manifest - ordered owner records.
    Returns: None when all required modules are ready.
    """
    if diagnostics.verbose:
        print(f'row={row["name"]!r} manifest={len(manifest)}', file=sys.stderr)
    for provider in manifest:
        if provider['name'] in row.get('install_requires', ()) and not installed_owner_ready(provider):
            raise ValueError(f"{provider['name']}: missing or incomplete {provider['installed_file']}")
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def include_install_prerequisites(actions, manifest, projects, offline, dry_run):
    """Add the default action for each missing prerequisite in profile order.

    Parameters: actions - prepared owner actions; manifest - ordered owner profile; projects - checkout parent; offline - require existing checkouts; dry_run - preview without cloning.
    Returns: ordered actions with each prerequisite installed once.
    """
    if diagnostics.verbose:
        print(f'actions={len(actions)} manifest={len(manifest)} projects={projects!r} offline={offline!r} dry_run={dry_run!r}', file=sys.stderr)
    installing = {row['name'] for _, action, _, row in actions if action in ('install', 'all', 'reconfigure')}
    removing = {row['name'] for _, action, ids, row in actions if action == 'uninstall' and ids}
    installed = {row['name'] for row in manifest if row.get('installed_file')
                 and installed_owner_ready(row)}
    implied = set()
    for row in reversed(manifest):
        if row['name'] in installing:
            required = set(row.get('install_requires', ()))
            # ACC component removals retain the core used by Keyboard Workflows.
            # A missing core would require a default install that can undo removal.
            validate_prerequisite_removal(row['name'], removing, required - installed)
            missing = required - installing - installed
            implied.update(missing)
            installing.update(missing)
    result = actions
    if implied:
        by_owner = {}
        for action in actions:
            by_owner.setdefault(action[3]['name'], []).append(action)
        result = []
        for row in manifest:
            name = row['name']
            if name in implied:
                checkout = ensure_checkout(row, projects, offline, dry_run)
                ids = row.get('default_components') or None
                if ids is not None and (checkout / row['installer']).is_file():
                    validate_component_ids(ids, read_components(checkout, row))
                result.append((checkout, 'install', ids, row))
            result.extend(by_owner.get(name, ()))
    if diagnostics.verbose:
        print(f'actions={len(result)}', file=sys.stderr)
    return result


def prepare_acc_install_inputs(plan, projects, offline, dry_run):
    """Make ACC's delegated installer and instruction sources available before applying.

    Parameters: plan - complete owner actions; projects - checkout parent; offline - require existing checkouts; dry_run - preview without cloning.
    Returns: None after verifying or staging the configured sources for a planned ACC install.
    """
    if diagnostics.verbose:
        print(f'plan={len(plan)} projects={projects!r} offline={offline!r} dry_run={dry_run!r}', file=sys.stderr)
    if any(row['name'] == ACC_OWNER and action in ('install', 'all', 'reconfigure')
           for _, action, _, row in plan):
        prepared = {row['name'] for _, _, _, row in plan}
        for variable, (name, installer) in ACC_INSTALL_CHECKOUTS.items():
            if name in prepared or os.environ.get(variable):
                continue
            dependency = {'name': name, 'installer': installer, 'kind': 'local',
                          'source': owner_source(name)}
            ensure_checkout(dependency, projects, offline, dry_run)
    if diagnostics.verbose:
        print(None, file=sys.stderr)
