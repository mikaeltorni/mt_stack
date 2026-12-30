"""Speak the installer protocol of one external owner."""
import os
import re
import signal
import subprocess
import sys
from threading import local
from time import monotonic

from hub import diagnostics

from hub.arguments import parse_identifier
from hub.profile import LUKS_OWNER
from hub.registry import validate_selection

QUERY_TIMEOUT = 30
_query_scope = local()

LUKS_ENVIRONMENT = (
    'LKS_TARGET_DEVICE', 'LKS_CONFIRM_DEVICE', 'LKS_PASSPHRASE_FILE',
    'LKS_ALLOW_FORMAT', 'LKS_ALLOW_WIPE_SIGNATURES', 'LKS_MAPPING_NAME',
    'LKS_MOUNT_POINT',
)


def parse_component_output(output):
    """Parse the tab-separated owner component protocol once.

    Parameters: output - raw component discovery stdout.
    Returns: named records with original fields, a converted default boolean and prerequisite IDs.
    """
    if diagnostics.verbose:
        print(f'output={len(output)}', file=sys.stderr)
    result = []
    for line in output.splitlines():
        fields = line.split('\t')
        if len(fields) < 3 or fields[2] not in ('on', 'off'):
            raise ValueError('owner returned malformed component metadata')
        identifier = parse_identifier(fields[0])
        result.append({'name': identifier, 'fields': fields, 'default': fields[2] == 'on', 'requires': tuple(fields[4].replace(',', ' ').split()) if len(fields) > 4 else ()})
    if diagnostics.verbose:
        print(f"components={len(result)}", file=sys.stderr)
    return result


def read_components(checkout, row):
    """Query component definitions from the accepted external owner.
    Parameters: checkout - validated checkout path; row - accepted owner metadata.
    Returns: parsed named component records.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r}, row={row["name"]!r}', file=sys.stderr)
    output = query_owner(checkout, row, '--list-components')
    result = parse_component_output(output)
    validate_component_records(result)
    if row.get('default_components'):
        validate_component_ids(row['default_components'], result)
        for record in result:
            record['default'] = record['name'] in row['default_components']
            record['fields'][2] = 'on' if record['default'] else 'off'
    if diagnostics.verbose:
        print(f"components={len(result)}", file=sys.stderr)
    return result


def owner_environment():
    """Pass the selected diagnostic level to owner processes.
    Parameters: none.
    Returns: a copy of the process environment with the hub verbosity setting.
    """
    if diagnostics.verbose:
        print('parameters=none', file=sys.stderr)
    result = dict(os.environ, MT_STACK_VERBOSE=str(int(diagnostics.verbose)))
    if diagnostics.verbose:
        print('result=<redacted environment>', file=sys.stderr)
    return result


def apply_owner_mode(command, environment):
    """Carry the selected mode through sudo's environment reset.
    Parameters: command - prepared owner argv; environment - child environment.
    Returns: owner argv with the mode set inside elevated invocations.
    """
    if diagnostics.verbose:
        print('command=<redacted argv> environment=<redacted>', file=sys.stderr)
    if command[0] == 'sudo':
        position = command.index('--') + 2
        command = [*command[:position], 'MT_STACK_VERBOSE=' + environment['MT_STACK_VERBOSE'], *command[position:]]
    if diagnostics.verbose:
        print("result=<redacted argv>", file=sys.stderr)
    return command


def run_owner_installer(command, checkout):
    """Run an owner action with child reboot requests suppressed.

    Parameters: command - prepared owner installer arguments; checkout - owner directory.
    Returns: None after the owner succeeds.
    """
    if diagnostics.verbose:
        print(f'command=<redacted argv> checkout={checkout!r}', file=sys.stderr)
    environment = dict(owner_environment(), INSTALLER_NO_REBOOT='1', ISC_NO_REBOOT='1')
    command = apply_owner_mode(command, environment)
    subprocess.run(command, cwd=checkout, check=True, env=environment)
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def owner_command(checkout, row, arguments, elevated=False):
    """Build an owner command with elevation when the operation needs root.

    Parameters: checkout - verified external checkout; row - selected owner with its environment; arguments - owner installer operands; elevated - whether this operation needs sudo.
    Returns: installer argv with reboot suppression, system receipts and explicit LUKS environment names for sudo actions.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r} arguments={arguments!r} elevated={elevated!r}', file=sys.stderr)
    command = ['bash', str(checkout / 'install.sh'), *arguments]
    if row['name'] == 'linux_installations_setup' or elevated:
        sudo_command = ['sudo']
        if row['name'] == LUKS_OWNER:
            sudo_command.append('--preserve-env=' + ','.join(LUKS_ENVIRONMENT))
        command = [*sudo_command, '--', 'env', 'INSTALLER_NO_REBOOT=1', 'ISC_NO_REBOOT=1',
                   'ISC_RECEIPT_DIR=/var/lib/mt-stack/receipts', *command]
    elif row.get('environment'):
        command = ['env', *(f'{name}={value}' for name, value in row['environment'].items()), *command]
    if diagnostics.verbose:
        print("result=<redacted argv>", file=sys.stderr)
    return command


def owner_action_commands(checkout, action, ids, row):
    """Build lifecycle commands with elevation for selected system components.

    Parameters: checkout - verified external owner checkout; action - accepted lifecycle action; ids - selected component tuple or None; row - owner metadata.
    Returns: ordered argv lists for the selected owner.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} action={action!r} ids={ids!r} row={row["name"]!r}', file=sys.stderr)
    luks_action = row['name'] == LUKS_OWNER and (action == 'all' or bool(ids))
    if ids is None:
        commands = [owner_command(checkout, row, ['--all' if action == 'all' else '--default'], elevated=luks_action)]
    else:
        flag = {'configure': '--configure-component', 'install': '--select', 'reconfigure': '--reconfigure', 'uninstall': '--uninstall'}[action]
        if row['name'] == 'linux_programming_setup' and 'cursor' in ids:
            package = owner_command(checkout, row, [flag, 'cursor'], elevated=True)
            remaining = tuple(component for component in ids if component != 'cursor')
            commands = [owner_command(checkout, row, [flag, ','.join(remaining)])] if remaining else []
            if action == 'uninstall':
                commands.append(package)
            else:
                commands.insert(0, package)
        else:
            commands = [owner_command(checkout, row, [flag, ','.join(ids)], elevated=luks_action)]
    if diagnostics.verbose:
        print(f"commands={len(commands)}", file=sys.stderr)
    return commands


def validate_component_ids(ids, records):
    """Accept a known component set, including an explicit core-only selection.

    Parameters: ids - converted component names; records - parsed owner metadata.
    Returns: the accepted IDs unchanged.
    """
    if diagnostics.verbose:
        print(f'ids={ids!r} records={len(records)}', file=sys.stderr)
    if ids:
        validate_selection(ids, records, component_ids=True)
    if diagnostics.verbose:
        print(ids, file=sys.stderr)
    return ids


def parse_owner_states(output):
    """Convert owner installation-state rows once.

    Parameters: output - raw two-column installed/absent or legacy 1/0 protocol.
    Returns: a mapping of component IDs to installed booleans.
    """
    if diagnostics.verbose:
        print(f'output={len(output)}', file=sys.stderr)
    result = {}
    for line in output.splitlines():
        fields = line.split('\t')
        if len(fields) != 2 or fields[1] not in ('installed', 'absent', '1', '0'):
            raise ValueError('owner returned malformed detection metadata')
        identifier = parse_identifier(fields[0])
        if identifier in result:
            raise ValueError('owner returned duplicate detection metadata')
        result[identifier] = fields[1] in ('installed', '1')
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def read_owner_states(checkout, row, records):
    """Read and validate installation state against the owner's known component set.

    Parameters: checkout - accepted owner checkout; row - registry metadata; records - converted component records.
    Returns: one installed boolean for every catalog component.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r} records={len(records)}', file=sys.stderr)
    result = parse_owner_states(query_owner(checkout, row, '--detect'))
    validate_component_ids(tuple(result), records)
    missing = [record['name'] for record in records if record['name'] not in result]
    if missing:
        raise ValueError(f"{row['name']}: incomplete detection metadata, missing {', '.join(missing)}")
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def validate_query_result(result, optional):
    """Require successful metadata reads, allowing unsupported optional queries.

    Parameters: result - completed owner query; optional - permit unavailable optional metadata.
    Returns: raw stdout on success or empty text for an unsupported optional query.
    """
    if diagnostics.verbose:
        print(f'result.returncode={result.returncode} optional={optional!r}', file=sys.stderr)
    if result.returncode:
        diagnostic = result.stderr.strip() or result.stdout.strip()
        flag = result.args[-1]
        unsupported = optional and result.returncode > 0 and re.fullmatch(
            r"(?:.*?: )?(?:unknown|unsupported|unrecognized|invalid) (?:option|argument|flag):? "
            r"['\"]?" + re.escape(flag) + r"['\"]?", diagnostic, re.IGNORECASE,
        )
        if optional and result.returncode == 2 and not unsupported:
            unsupported = re.fullmatch(
                r"usage: (?P<program>\S+)[^\n]*\n(?:[ \t][^\n]*\n)*"
                r"(?P=program): error: unrecognized arguments: " + re.escape(flag),
                diagnostic,
            )
        if not unsupported:
            raise ValueError(f'owner metadata query failed: {flag}: {diagnostic or result.returncode}')
    value = result.stdout if result.returncode == 0 else ''
    if diagnostics.verbose:
        print(f"output_chars={len(value)}", file=sys.stderr)
    return value


def set_query_scope(deadline, cancelled):
    """Share one discovery budget across each worker's owner commands.
    Parameters: deadline - absolute monotonic cutoff; cancelled - batch stop event.
    Returns: None.
    """
    if diagnostics.verbose:
        print(f'deadline={deadline} cancelled={cancelled}', file=sys.stderr)
    _query_scope.deadline = deadline
    _query_scope.cancelled = cancelled
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def remaining_budget():
    """Reject cancelled discovery before starting or waiting on an owner.
    Parameters: none.
    Returns: seconds remaining, unlimited for individual queries.
    """
    if diagnostics.verbose:
        print('parameters=none', file=sys.stderr)
    remaining = getattr(_query_scope, 'deadline', float('inf')) - monotonic()
    if remaining <= 0 or (hasattr(_query_scope, 'cancelled') and _query_scope.cancelled.is_set()):
        raise ValueError('metadata discovery deadline exceeded or cancelled')
    if diagnostics.verbose:
        print(remaining, file=sys.stderr)
    return remaining


def communicate_query(process, operation):
    """Wait for owner output while observing both command and batch limits.
    Parameters: process - running owner process; operation - owner and query flag.
    Returns: command stdout and stderr.
    """
    if diagnostics.verbose:
        print(f'process={process} operation={operation}', file=sys.stderr)
    cutoff = monotonic() + QUERY_TIMEOUT
    while True:
        budget = remaining_budget()
        remaining = cutoff - monotonic()
        if remaining <= 0:
            raise ValueError(f'{operation} timed out after {QUERY_TIMEOUT} seconds')
        try:
            result = process.communicate(timeout=min(remaining, budget, 0.1))
            break
        except subprocess.TimeoutExpired:
            continue
    if diagnostics.verbose:
        print('result=<owner output>', file=sys.stderr)
    return result


def query_owner(checkout, row, flag, optional=False):
    """Read one owner protocol without sourcing its implementation.

    Parameters: checkout - accepted external owner; row - registry metadata; flag - metadata query; optional - accept unsupported optional metadata.
    Returns: the validated raw owner reply, using read-only sudo detection when an explicit LUKS target is supplied.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r} flag={flag!r} optional={optional!r}', file=sys.stderr)
    environment = dict(owner_environment(), **row.get('environment', {}))
    luks_detection = row['name'] == LUKS_OWNER and flag == '--detect' and bool(environment.get('LKS_TARGET_DEVICE'))
    command = (owner_command(checkout, row, [flag], elevated=True) if luks_detection
               else ['bash', str(checkout/row['installer']), flag])
    command = apply_owner_mode(command, environment)
    # Keep interactive sudo on the terminal. Isolate other queries so a
    # stalled helper cannot outlive its owner or keep the output pipes open.
    remaining_budget()
    with subprocess.Popen(command, cwd=checkout, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=environment,
                          start_new_session=not luks_detection) as process:
        try:
            stdout, stderr = communicate_query(process, f"{row['name']} {flag}")
        except BaseException:
            if luks_detection:
                process.kill()
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            raise
        reply = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    result = validate_query_result(reply, optional)
    if diagnostics.verbose:
        print(f"output_chars={len(result)}", file=sys.stderr)
    return result


def parse_configurable_output(output):
    """Convert configurable component identifiers from an owner query.

    Parameters: output - newline-separated owner IDs.
    Returns: a tuple of unchanged identifiers.
    """
    if diagnostics.verbose:
        print(f'output={len(output)}', file=sys.stderr)
    result = tuple(output.splitlines())
    if diagnostics.verbose:
        print(f"configurable={len(result)}", file=sys.stderr)
    return result


def parse_config_values(output):
    """Parse optional friendly values for the component menu.
    Parameters: output - tab-separated owner IDs and display values.
    Returns: component IDs mapped to their current display values.
    """
    if diagnostics.verbose:
        print('output=<owner display values>', file=sys.stderr)
    values = {}
    for line in output.splitlines():
        fields = line.split('\t')
        if len(fields) != 2 or fields[0] in values or '\0' in line:
            raise ValueError('owner returned malformed component configuration values')
        values[parse_identifier(fields[0])] = fields[1]
    if diagnostics.verbose:
        print(f'values=<display values for {tuple(values)}>', file=sys.stderr)
    return values


def read_owner_snapshot(checkout, row):
    """Read component choices, installed state and optional configuration routing.

    Parameters: checkout - accepted external owner; row - registry metadata.
    Returns: parsed component dictionaries suitable for the shared menu.
    """
    if diagnostics.verbose:
        print(f'checkout={checkout!r} row={row["name"]!r}', file=sys.stderr)
    records = read_components(checkout, row)
    states = read_owner_states(checkout, row, records)
    configure = parse_configurable_output(query_owner(checkout, row, '--list-configurable-components', True))
    validate_component_ids(configure, records)
    on_select, values = (), {}
    if configure:
        on_select = parse_configurable_output(query_owner(checkout, row, '--list-select-configure-components', True))
        values = parse_config_values(query_owner(checkout, row, '--list-component-config-values', True))
        editable = [record for record in records if record['name'] in configure]
        validate_component_ids(on_select, editable)
        validate_component_ids(tuple(values), editable)
    for record in records:
        record['configure_on_select'] = record['name'] in on_select
        record['config_value'] = values.get(record['name'], '')
        record['installed'] = states[record['name']]
        record['configure'] = record['name'] in configure
        if record['configure']:
            command, = owner_action_commands(checkout, 'configure', (record['name'],), row)
            record['configure_command'] = command
    if diagnostics.verbose:
        print(f"records={len(records)}", file=sys.stderr)
    return records


def validate_component_records(records):
    """Require unique component IDs and owner-local prerequisite references.

    Parameters: records - converted component metadata.
    Returns: None when identifiers and all prerequisites are consistent.
    """
    if diagnostics.verbose:
        print(f'records={len(records)}', file=sys.stderr)
    validate_component_ids(tuple(row['name'] for row in records), records)
    for row in records:
        validate_component_ids(row['requires'], records)
    if diagnostics.verbose:
        print(None, file=sys.stderr)
