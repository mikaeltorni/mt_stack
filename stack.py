"""Select and install separate public Linux setup repositories."""
import argparse
import json
import os
import shlex
import subprocess
import sys

from hub import diagnostics
import tempfile
from contextlib import redirect_stdout
from itertools import groupby
from pathlib import Path

from hub.arguments import parse_arguments
from hub.checkouts import ensure_checkout, owner_checkout_path, require_external_path, validate_existing_checkouts
from hub.discovery import discover_owners
from hub.nvidia_preview import preview_nvidia_purge
from hub.owners import (
    owner_action_commands, owner_command, owner_environment, read_components,
    read_owner_states, run_owner_installer, validate_component_ids,
)
from hub.prerequisites import (
    include_install_prerequisites, plan_required_actions, prepare_acc_install_inputs,
    require_installed_prerequisites, require_owner_files, require_reconfigurable, validate_action,
)
from hub.profile import ACC_OWNER, LUKS_OWNER, ROOT
from hub.registry import inspect_registry, load_manifest, validate_selection


def install_repositories(names, manifest, dry_run, projects, offline, components, action='install'):
    """Resolve a complete install, reconfigure or removal plan before applying any owner.

    Parameters: names - converted owner names or None for defaults; manifest - validated owner profile; dry_run - preview only; projects - external parent; offline - forbid cloning; components - converted owner/component assignments or None; action - converted install/all/reconfigure/uninstall selector.
    Returns: None after exact owner commands have completed or been previewed.
    """
    if diagnostics.verbose:
        print(f'names={names!r} manifest={len(manifest)} dry_run={dry_run!r} projects={projects!r} offline={offline!r} components={components!r} action={action!r}', file=sys.stderr)
    selectable = [row for row in manifest if not row.get('dependency_only')]
    if names is None:
        names = tuple(row['name'] for row in selectable if action == 'all' or row['default'])
    selected = validate_selection(names, selectable)
    choices = validate_component_assignments(components, selected)
    actions = []
    for row in selected:
        checkout = ensure_checkout(row, projects, offline, dry_run)
        profile_ids = (row.get('default_components') or None) if action == 'install' else None
        ids = choices.get(row['name'], profile_ids)
        owner_action = action
        if action == 'all' and ids is None and row['name'] == 'linux_programming_setup' and checkout.exists():
            ids = tuple(record['name'] for record in read_components(checkout, row))
        if action in ('uninstall', 'reconfigure') and ids is None:
            if dry_run and not checkout.exists():
                raise ValueError(f"{row['name']}: cannot determine installed components without its checkout. "
                                 "Fetch the catalog with --list-components first or supply --components ID.")
            records = read_components(checkout, row)
            states = read_owner_states(checkout, row, records)
            ids = tuple(record['name'] for record in records if states.get(record['name'], False))
            if not ids:
                continue
        elif ids is not None and (checkout / row['installer']).is_file():
            records = read_components(checkout, row)
            validate_component_ids(ids, records)
            if action == 'reconfigure':
                validate_action(action, ids)
                require_reconfigurable(checkout, row, records, ids)
        if action == 'all' and ids is not None:
            owner_action = 'install'
        actions.append((checkout, owner_action, ids, row))
    execute_actions(actions, dry_run, manifest, projects, offline)
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def require_single_owner(selected):
    """Require an unambiguous owner for an unqualified component selection.
    Parameters: selected - accepted repository records.
    Returns: None when exactly one owner is selected.
    """
    if diagnostics.verbose:
        print(f'selected={len(selected)}', file=sys.stderr)
    if len(selected) != 1:
        raise ValueError('unqualified --components requires exactly one selected repository')
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def operate_repository(name, projects, offline, dry_run, configure, manifest):
    """Open dependency-aware configuration or print the owner component definitions.
    Parameters: name - parsed repository name; manifest - validated owner profile; projects - external parent; offline - forbid cloning; dry_run - preview only; configure - open the owner menu.
    Returns: None after a successful owner action or preview.
    """
    if diagnostics.verbose:
        print(f'name={name!r}, manifest={len(manifest)}, projects={projects!r}, offline={offline!r}, dry_run={dry_run!r}, configure={configure!r}', file=sys.stderr)
    row = validate_selection((name,), [row for row in manifest if not row.get('dependency_only')])[0]
    terminal = sys.stdin.isatty() and sys.stdout.isatty()
    if configure and not terminal and not dry_run:
        raise ValueError('--configure requires a terminal; use --dry-run to preview or --select for scripted installation')
    if configure and (row.get('requires') or row.get('setup_requires') or row.get('install_requires')):
        if terminal:
            actions = choose_repositories([{**row, 'default': True}], projects, offline, dry_run)
            if actions is not None:
                execute_actions(actions, dry_run, manifest, projects, offline)
        else:
            install_repositories((name,), manifest, dry_run, projects, offline, None)
        if diagnostics.verbose:
            print(None, file=sys.stderr)
        return
    checkout = ensure_checkout(row, projects, offline, dry_run)
    command = owner_command(checkout, row, [], elevated=row['name'] == LUKS_OWNER) if configure else ['bash', str(checkout / row['installer']), '--list-components']
    if dry_run:
        print(shlex.join(command))
    elif configure:
        run_owner_installer(command, checkout)
    else:
        for record in read_components(checkout, row):
            print('\t'.join(record['fields']))
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def aggregate_checkouts(manifest, projects, offline, dry_run, compact=False):
    """Resolve aggregate menu and query inputs in profile order.

    Parameters: manifest - validated owner profile; projects - external checkout parent; offline - forbid clones; dry_run - preview missing public checkouts; compact - omit routine query clone messages.
    Returns: ordered owner and path pairs for required owners, available optional owners, and optional public owners when fetching.
    """
    if diagnostics.verbose:
        print(f'manifest={len(manifest)} projects={projects!r} offline={offline!r} dry_run={dry_run!r} compact={compact!r}', file=sys.stderr)
    require_external_path(projects)
    candidates = []
    existing = []
    for row in manifest:
        if row.get('dependency_only'):
            continue
        path = owner_checkout_path(projects, row['name']).resolve()
        if path.exists():
            existing.append((row, path))
        elif row['kind'] == 'local' and not row['default'] and (offline or not row['fetch_optional']):
            continue
        else:
            path = None
        candidates.append((row, path))
    validate_existing_checkouts(existing)
    result = [(row, path if path is not None else ensure_checkout(row, projects, offline, dry_run, compact))
              for row, path in candidates]
    if diagnostics.verbose:
        print(f'checkouts={len(result)}', file=sys.stderr)
    return result


def choose_repositories(manifest, projects, offline, dry_run):
    """Run the shared multi-repository component menu and build exact actions.

    Parameters: manifest - validated owner profile; projects - external checkout parent; offline - forbid clones; dry_run - preview actions and missing checkout paths.
    Returns: an owner action list, or None when the user cancels.
    """
    if diagnostics.verbose:
        print(f'manifest={len(manifest)} projects={projects!r} offline={offline!r} dry_run={dry_run!r}', file=sys.stderr)
    validate_menu_terminal()
    snapshots = []
    owners = {}
    checkouts = aggregate_checkouts(manifest, projects, offline, dry_run)
    for row, checkout, records, _ in discover_owners(checkouts, 'menu'):
        owners[row['name']] = (row, checkout, records)
        snapshots.append({'name': row['name'], 'label': row['name'] + ' — ' + row['purpose'], 'enabled': row['default'], 'checkout': str(checkout), 'components': records})
    with tempfile.TemporaryDirectory(prefix='mt-stack-menu-') as directory:
        request = Path(directory) / 'request.json'
        reply = Path(directory) / 'reply.json'
        request.write_text(json.dumps(snapshots))
        subprocess.run(['bash', str(ROOT/'scripts/stack_menu.sh'), str(request), str(reply), '1' if dry_run else '0'], check=True, env=owner_environment())
        selection = parse_menu_output(reply.read_text())
    if selection is None:
        if diagnostics.verbose:
            print(None, file=sys.stderr)
        return None
    actions = []
    validate_menu_selection(selection, owners)
    for name, enabled, install, uninstall in selection:
        if not enabled:
            continue
        row, checkout, records = owners[name]
        if uninstall:
            actions.append((checkout, 'uninstall', uninstall, row))
        if install or not uninstall:
            actions.append((checkout, 'install', install if records else None, row))
    if diagnostics.verbose:
        print(f'actions={len(actions)}', file=sys.stderr)
    return actions


def validate_component_assignments(assignments, selected):
    """Require unambiguous, nonduplicate component choices for selected owners.

    Parameters: assignments - converted owner/ID tuples or None; selected - accepted repository rows.
    Returns: a mapping of explicitly configured owner names to unchanged ID tuples.
    """
    if diagnostics.verbose:
        print(f'assignments={assignments!r} selected={len(selected)}', file=sys.stderr)
    result = {}
    for owner, ids in assignments or ():
        if owner is None:
            require_single_owner(selected)
            owner = selected[0]['name']
        validate_selection((owner,), selected)
        if owner in result:
            raise ValueError('duplicate component assignment for ' + owner)
        result[owner] = ids
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def require_safe_nvidia_removal(checkout, dry_run):
    """Warn about NVIDIA data and block removal by legacy ACC installers.
    Parameters: checkout - external ACC checkout; dry_run - preview commands only.
    Returns: None when previewing or when the owner supports safe removal.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} dry_run={dry_run!r}', file=sys.stderr)
    purge_requested = os.environ.get('ACC_PURGE_NVIDIA_DATA') == '1'
    marker = checkout / 'installer/nvidia-removal-v1'
    if not marker.is_file() or marker.read_bytes().strip() != b'preserve-by-default':
        message = 'Update linux_agent_command_center before removal. This checkout lacks verified NVIDIA data protection.'
        if not dry_run:
            raise ValueError(message)
        if purge_requested:
            print('NVIDIA purge requested but blocked by the unsupported installer.', file=sys.stderr)
        print(message, file=sys.stderr)
    elif purge_requested:
        status = f': {preview_nvidia_purge()}' if dry_run else '.'
        print(f'NVIDIA purge requested{status} '
              'Back up sessions and settings before using ACC_PURGE_NVIDIA_DATA=1.', file=sys.stderr)
    else:
        print('NVIDIA removal will keep NVIDIA data in place by default. '
              'Back up sessions and settings before using ACC_PURGE_NVIDIA_DATA=1.', file=sys.stderr)
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def execute_actions(actions, dry_run, manifest, projects, offline):
    """Execute the same prepared owner actions for terminal and CLI selections.

    Parameters: actions - checkout/action/component/owner tuples; dry_run - preview only; manifest - ordered registry; projects - external checkout parent; offline - forbid checkout fetches.
    Returns: None after every requested command succeeds or is previewed.
    """
    if diagnostics.verbose:
        print(f'actions={len(actions)} dry_run={dry_run!r} manifest={len(manifest)} projects={projects!r} offline={offline!r}', file=sys.stderr)
    for checkout, action, ids, row in actions:
        validate_action(action, ids)
        if row['name'] == ACC_OWNER and action == 'uninstall' and 'nvidia_notify_hook' in (ids or ()):
            require_safe_nvidia_removal(checkout, dry_run)
    expanded = include_install_prerequisites(actions, manifest, projects, offline, dry_run)
    plan, verify = plan_required_actions(expanded, manifest, projects, offline, dry_run)
    if any(row['name'] == LUKS_OWNER and (action == 'all' or
           (action != 'uninstall' and 'encrypted_volume' in (ids or ())))
           for _, action, ids, row in plan):
        print('Warning: encrypted_volume provisioning can erase a device. Check the target before confirming.', file=sys.stderr)
    if any(row['name'] == 'linux_keyboard_workflows' and (action == 'all' or
           (action != 'uninstall' and 'key_logging' in (ids or ())))
           for _, action, ids, row in plan):
        print('Warning: key_logging records typed keys locally, including passwords. Enable it only for short debugging sessions.', file=sys.stderr)
    if dry_run:
        missing = {row['name'] for path, _, _, row in plan if not path.exists()}
        if missing:
            print(f'Preview only. Component IDs and defaults are unverified for {len(missing)} missing checkouts. '
                  'Use --list-components OWNER without --dry-run to fetch and inspect a catalog.', file=sys.stderr)
    prepare_acc_install_inputs(plan, projects, offline, dry_run)
    for owner, steps in groupby(plan, key=lambda step: step[3]['name']):
        for checkout, action, ids, row in steps:
            if not dry_run and action != 'uninstall' and row.get('install_requires'):
                require_owner_files(row, manifest)
            for command in owner_action_commands(checkout, action, ids, row):
                print(shlex.join(command))
                if not dry_run:
                    try:
                        run_owner_installer(command, checkout)
                    except subprocess.CalledProcessError as error:
                        raise ValueError(f'{owner} failed (exit {error.returncode}). Later steps stopped. '
                                         'Earlier changes may remain. Run --detect before retrying.') from error
        if not dry_run and action != 'uninstall' and owner in verify:
            require_installed_prerequisites(checkout, row, verify[owner])
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def validate_menu_terminal():
    """Require a terminal for the shared key-driven selection interface.

    Parameters: none.
    Returns: None when stdin and stdout are real terminals.
    """
    if diagnostics.verbose:
        print('parameters=none', file=sys.stderr)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError('--menu requires a terminal; use --select for scripted installation')
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def query_repositories(mode, projects, offline, dry_run, manifest):
    """Inspect every linked owner without executing any installation action.

    Parameters: mode - converted detect/export selector; manifest - registry metadata; projects - external checkout parent; offline - forbid cloning; dry_run - preview missing clones on stderr.
    Returns: formatted component states or a shared master JSON document for owners available to query.
    """
    if diagnostics.verbose:
        print(f'mode={mode!r} manifest={len(manifest)} projects={projects!r} offline={offline!r} dry_run={dry_run!r}', file=sys.stderr)
    lines = []
    document = {'schema_version': 1, 'scope': 'master', 'repos': {}}
    with redirect_stdout(sys.stderr):
        checkouts = aggregate_checkouts(manifest, projects, offline, dry_run, compact=not diagnostics.verbose)
    available = [(row, path) for row, path in checkouts if not dry_run or path.exists()]
    if len(available) != len(checkouts):
        print(f'Partial {mode} preview. Skipped {len(checkouts)-len(available)} unavailable checkouts.', file=sys.stderr)
    for row, checkout, records, states in discover_owners(available, mode):
        if mode == 'detect':
            lines.extend(row['name'] + '\t' + record['name'] + '\t' + ('installed' if states.get(record['name'], False) else 'absent') for record in records)
        else:
            document['repos'][row['name']] = {'enabled': int(row['default']), 'components': {record['name']: {'on': int(record['default']), 'uninstall': 0} for record in records}}
    result = '\n'.join(lines) if mode == 'detect' else json.dumps(document, indent=2, sort_keys=True)
    if diagnostics.verbose:
        print(f'output_chars={len(result)}', file=sys.stderr)
    return result


def parse_menu_output(output):
    """Convert the shared menu's explicit action document once.

    Parameters: output - raw JSON reply from the menu bridge.
    Returns: converted owner/enable/install/remove tuples, or None on cancellation.
    """
    if diagnostics.verbose:
        print(f'output={len(output)}', file=sys.stderr)
    document = json.loads(output)
    if document.get('cancelled'):
        if diagnostics.verbose:
            print(None, file=sys.stderr)
        return None
    result = tuple((row['name'], row['enabled'], tuple(row['install']), tuple(row['uninstall'])) for row in document['repositories'])
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def validate_menu_selection(selection, owners):
    """Require exact known owners and disjoint accepted component actions.

    Parameters: selection - converted menu tuples; owners - accepted owner metadata/checkouts/components.
    Returns: None after every selected action has passed validation.
    """
    if diagnostics.verbose:
        print(f'selection={selection!r} owners={len(owners)}', file=sys.stderr)
    validate_selection(tuple(row[0] for row in selection), [value[0] for value in owners.values()])
    for name, enabled, install, uninstall in selection:
        if not isinstance(enabled, bool):
            raise ValueError('menu returned an invalid enabled state')
        records = owners[name][2]
        validate_component_ids(install, records)
        validate_component_ids(uninstall, records)
        if set(install) & set(uninstall):
            raise ValueError('menu cannot install and remove the same component')
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def apply_stack_request(interface, owners, dry_run, projects, offline, components, action, manifest):
    """Execute an accepted menu or CLI request through the same action operations.

    Parameters: interface - menu/auto/cli selector; owners - converted owner tuple; dry_run - preview actions; projects - resolved checkout parent; offline - forbid cloning; components - converted component assignments; action - install/all/reconfigure/uninstall selector; manifest - repository registry.
    Returns: None after completion or cancellation.
    """
    if diagnostics.verbose:
        print(f'interface={interface!r} owners={owners!r} dry_run={dry_run!r} projects={projects!r} offline={offline!r} components={components!r} action={action!r} manifest={len(manifest)}', file=sys.stderr)
    if interface == 'menu' or (interface == 'auto' and sys.stdin.isatty()):
        actions = choose_repositories(manifest, projects, offline, dry_run)
        if actions is not None:
            execute_actions(actions, dry_run, manifest, projects, offline)
    else:
        install_repositories(owners, manifest, dry_run, projects, offline, components, action)
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def main(arguments):
    """Route converted options to registry queries or shared lifecycle operations.
    Parameters: arguments - raw command line arguments.
    Returns: zero for successful queries or actions, two for rejected or failed operations.
    """
    if diagnostics.verbose:
        print(f'arguments={arguments!r}', file=sys.stderr)
    selector, converted, profile = parse_arguments(arguments)
    try:
        manifest = load_manifest(*profile)
        if selector == 'owner':
            operate_repository(*converted, manifest)
        elif selector == 'query':
            result = query_repositories(*converted, manifest)
            print(result)
        elif selector == 'registry':
            result = inspect_registry(*converted, manifest)
            print(result)
        elif selector == 'apply':
            apply_stack_request(*converted, manifest)
    except (ValueError, argparse.ArgumentTypeError, OSError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        if diagnostics.verbose:
            print(2, file=sys.stderr)
        return 2
    if diagnostics.verbose:
        print(0, file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
