"""Parse the hub command line into converted operands."""
import argparse
import os
import re
import sys

from hub import diagnostics
from pathlib import Path


def parse_identifier(text):
    """Recognize one complete owner or component identifier without domain lookups.

    Parameters: text - raw identifier token.
    Returns: the accepted identifier unchanged, or a syntax error.
    """
    if diagnostics.verbose:
        print(f'text={text!r}', file=sys.stderr)
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]*', text):
        raise argparse.ArgumentTypeError('expected one owner or component identifier')
    if diagnostics.verbose:
        print(text, file=sys.stderr)
    return text


def parse_identifier_list(text, allow_empty):
    """Convert a complete comma-separated identifier list before dispatch.

    Parameters: text - raw operand text; allow_empty - preserve an explicit empty component selection.
    Returns: a tuple of syntactically accepted identifier strings.
    """
    if diagnostics.verbose:
        print(f'text={text!r} allow_empty={allow_empty!r}', file=sys.stderr)
    result = () if not text and allow_empty else tuple(parse_identifier(token) for token in text.split(','))
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def parse_repository_ids(text):
    """Parse the required owner list for installation or maintenance.

    Parameters: text - raw comma-separated owner operand.
    Returns: a nonempty tuple of syntactically accepted owner identifiers.
    """
    if diagnostics.verbose:
        print(f'text={text!r}', file=sys.stderr)
    result = parse_identifier_list(text, False)
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


class UniqueMode(argparse.Action):
    """Accept a mode only once, including when its value uses the equals form."""

    def __call__(self, parser, namespace, values, option_string=None):
        """Store the first mode occurrence and reject repeats.
        Parameters: self - registered action, parser - CLI parser, namespace - parsed options,
            values - converted operands, option_string - matched flag.
        Returns: None.
        """
        if diagnostics.verbose:
            print(f'self={self!r} parser={parser!r} namespace=<options> values={values!r} option_string={option_string!r}', file=sys.stderr)
        if getattr(namespace, self.dest) is not None:
            parser.error(f'{option_string} may only be specified once')
        setattr(namespace, self.dest, True if self.nargs == 0 else values)
        if diagnostics.verbose:
            print(None, file=sys.stderr)


def parse_arguments(arguments):
    """Convert installer syntax once.
    Parameters: arguments - raw command line argument strings.
    Returns: a dispatch selector, converted operation arguments and profile flag/path tuple.
    """
    if diagnostics.verbose:
        print(f'arguments={arguments!r}', file=sys.stderr)
    parser = argparse.ArgumentParser(allow_abbrev=False, description='Select and install separate public Linux setup repositories.')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--list-components', action=UniqueMode, type=parse_identifier, metavar='REPOSITORY', help='list components from one linked owner')
    mode.add_argument('--configure', action=UniqueMode, type=parse_identifier, metavar='REPOSITORY', help='open one owner selection menu')
    mode.add_argument('--check', action=UniqueMode, nargs=0, help='validate Linux scope and portable installer contracts')
    mode.add_argument('--menu', action=UniqueMode, nargs=0, help='choose repositories and components interactively')
    mode.add_argument('--list', action=UniqueMode, nargs=0, help='list repository names and purposes')
    mode.add_argument('--select', action=UniqueMode, type=parse_repository_ids, help='install these comma-separated repositories and required components')
    mode.add_argument('--default', action=UniqueMode, nargs=0, help='install the default selection')
    mode.add_argument('--all', action=UniqueMode, nargs=0, help='install every component of every linked owner')
    mode.add_argument('--uninstall', action=UniqueMode, type=parse_repository_ids, metavar='REPOSITORIES', help='remove selected owner components')
    mode.add_argument('--reconfigure', action=UniqueMode, type=parse_repository_ids, metavar='REPOSITORIES', help='reapply selected or installed owner components')
    mode.add_argument('--detect', action=UniqueMode, nargs=0, help='show owner, component and installed/absent state')
    mode.add_argument('--export-selection', action=UniqueMode, nargs=0, help='export registry defaults in the shared master configuration format')
    parser.add_argument('--components', action='append', type=parse_component_assignment, help='IDs for one owner, or repeated OWNER=IDs for multiple owners')
    parser.add_argument('--projects-dir', type=lambda text: Path(text).expanduser().resolve(), default=Path(os.environ.get('MT_STACK_PROJECTS_DIR', str(Path.home()/'projects'))).expanduser().resolve(), help='external directory holding sibling checkouts')
    parser.add_argument('--offline', action='store_true', help='require existing checkouts; never clone')
    parser.add_argument('--workstation', action='store_true', help='use the opt-in profile of existing workstation owner checkouts')
    parser.add_argument('--fetch', action='store_true', help='with --workstation, clone missing owners using configured Git credentials')
    parser.add_argument('--dry-run', action='store_true', help='show installation commands without running them')
    parser.add_argument('--verbose', action='store_true', help='show detailed hub diagnostics on stderr')
    options = parser.parse_args(arguments)
    diagnostics.verbose = options.verbose
    if options.fetch and (not options.workstation or options.offline):
        parser.error('--fetch requires --workstation and cannot be combined with --offline')
    options.offline = options.offline or (options.workstation and not options.fetch)
    if options.components is not None:
        options.components = tuple(options.components)
    if options.components is not None and any((options.list, options.check,
                                               options.list_components is not None,
                                               options.configure is not None, options.menu, options.detect, options.export_selection)):
        parser.error('--components requires an installation selection')
    options.action = 'uninstall' if options.uninstall is not None else 'reconfigure' if options.reconfigure is not None else 'all' if options.all else 'install'
    options.owners = options.uninstall if options.uninstall is not None else options.reconfigure if options.reconfigure is not None else options.select
    options.query = 'detect' if options.detect else 'export' if options.export_selection else None
    options.owner = options.list_components or options.configure
    options.configure_owner = options.configure is not None
    options.registry_query = 'check' if options.check else 'list' if options.list else None
    if options.owner is not None:
        result = 'owner', (options.owner, options.projects_dir, options.offline, options.dry_run, options.configure_owner)
    elif options.query is not None:
        result = 'query', (options.query, options.projects_dir, options.offline, options.dry_run)
    elif options.registry_query is not None:
        result = 'registry', (options.registry_query,)
    else:
        interface = 'menu' if options.menu else 'auto' if not options.default and options.select is None and options.components is None and options.action == 'install' else 'cli'
        result = 'apply', (interface, options.owners, options.dry_run, options.projects_dir, options.offline, options.components, options.action)
    result = (*result, (options.workstation, options.projects_dir, options.offline))
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result


def parse_component_assignment(text):
    """Convert one legacy or owner-qualified component assignment.

    Parameters: text - raw IDs or OWNER=IDs option value.
    Returns: an optional owner name and a converted component-ID tuple.
    """
    if diagnostics.verbose:
        print(f'text={text!r}', file=sys.stderr)
    owner, separator, ids = text.partition('=')
    if separator:
        owner = parse_identifier(owner)
    value = ids if separator else text
    identifiers = parse_identifier_list(value, True)
    if len(set(identifiers)) != len(identifiers):
        raise argparse.ArgumentTypeError('duplicate component selection')
    result = (owner if separator else None, identifiers)
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result
