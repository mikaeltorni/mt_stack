"""Load, validate and describe the registered owner profiles."""
import json
import os
import sys

from hub import diagnostics
from pathlib import Path

from hub.checkouts import owner_checkout_path
from hub.profile import ACC_INSTALL_CHECKOUTS, ACC_OWNER, ROOT, owner_source

KEYBOARD_OWNER = 'linux_keyboard_workflows'
TTS_OWNER = 'linux_codex_claude_code_tts_announcements'
CLI_SETUP_OWNER = 'linux_codex_claude_code_setup'


def load_manifest(workstation, projects, offline):
    """Load and validate the selected repository profile.
    Parameters: workstation - whether to use existing workstation checkouts; projects - resolved projects parent; offline - forbid repository fetching.
    Returns: ordered validated owner metadata, optional fetch eligibility and explicit sibling checkout paths.
    """
    if diagnostics.verbose:
        print(f'workstation={workstation!r} projects={projects!r} offline={offline!r}', file=sys.stderr)
    result = json.loads((ROOT / ('workstation.json' if workstation else 'repositories.json')).read_text())
    if workstation:
        linked = json.loads((ROOT / 'repositories.json').read_text())
        validate_manifest(linked, False)
        public_owners = {row['name'] for row in linked}
        for row in result:
            row['source'] = owner_source(row['name'])
            row['installer'] = 'install.sh'
            row['kind'] = 'local'
            row['default'] = bool(row['default_components'])
            row['default_components'] = tuple(row['default_components'])
            row['fetch_optional'] = row['name'] in public_owners
    validate_manifest(result, workstation)
    for row in result:
        if row['name'] == 'linux_programming_setup':
            projects_dir = (os.environ.get('PGS_PROJECTS_DIR') or os.environ.get('PROJECTS_DIR')
                            or str(projects))
            prompts_dir = (os.environ.get('PGS_PROGRAMMING_PROMPTS_DIR')
                           or os.environ.get('PROGRAMMING_PROMPTS_DIR')
                           or str(projects / 'programming_prompts'))
            skills_repos = (os.environ.get('PGS_CURSOR_SKILLS_REPOS')
                            or os.environ.get('CURSOR_SKILLS_REPOS')
                            or ' '.join(owner['name'] for owner in result if not owner.get('dependency_only')))
            row['environment'] = {
                'PGS_OFFLINE': '1' if offline else os.environ.get('PGS_OFFLINE', '0'),
                'PGS_PROJECTS_DIR': projects_dir,
                'PGS_PROGRAMMING_PROMPTS_DIR': prompts_dir,
                'PGS_CURSOR_SKILLS_REPOS': skills_repos,
                # Preserve the names accepted by earlier owner versions and wrappers.
                'PROJECTS_DIR': projects_dir,
                'PROGRAMMING_PROMPTS_DIR': prompts_dir,
                'CURSOR_SKILLS_REPOS': skills_repos,
            }
        elif row['name'] == 'linux_configuration_setup':
            favorite_installer = (os.environ.get('CFG_LIS_INSTALL_SH')
                                  or os.environ.get('LIS_INSTALL_SH')
                                  or str(projects / 'linux_installations_setup' / 'install.sh'))
            row['environment'] = {
                'CFG_LIS_INSTALL_SH': favorite_installer,
                'LIS_INSTALL_SH': favorite_installer,
            }
        elif row['name'] == 'linux_codex_claude_code_setup':
            row['environment'] = {
                'PROGRAMMING_PROMPTS_DIR': os.environ.get('PROGRAMMING_PROMPTS_DIR') or str(projects / 'programming_prompts'),
            }
        elif row['name'] == ACC_OWNER:
            row['environment'] = {
                variable: os.environ.get(variable) or str(projects / name)
                for variable, (name, _) in ACC_INSTALL_CHECKOUTS.items()
            }
            row['environment']['CODEX_TOKEN_COUNTER_DIR'] = os.environ.get('CODEX_TOKEN_COUNTER_DIR') or str(projects / 'linux_codex_token_counter_dep')
        elif row['name'] == KEYBOARD_OWNER:
            acc = (os.environ.get('ACC_DIR') or os.environ.get('AGENT_COMMAND_CENTER_DIR')
                   or str(owner_checkout_path(projects, ACC_OWNER)))
            row['environment'] = {'ACC_DIR': acc, 'AGENT_COMMAND_CENTER_DIR': acc}
        elif row['name'] == TTS_OWNER:
            row['environment'] = {
                'TTS_CLI_SETUP_DIR': os.environ.get('TTS_CLI_SETUP_DIR') or str(projects / CLI_SETUP_OWNER),
                'TTS_CLI_SETUP_OFFLINE': '1' if offline else os.environ.get('TTS_CLI_SETUP_OFFLINE', '0'),
            }
    if diagnostics.verbose:
        print(f'manifest={len(result)}', file=sys.stderr)
    return result


def validate_selection(names, manifest, *, component_ids=False):
    """Accept a nonempty set of known named entries.
    Parameters: names - converted entry names; manifest - available named records;
        component_ids - whether to report an error as a component selection.
    Returns: selected records in registry order.
    """
    if diagnostics.verbose:
        print(f'names={names!r}, manifest={len(manifest)}, component_ids={component_ids!r}', file=sys.stderr)
    available = {row['name'] for row in manifest}
    if not names or any(name not in available for name in names):
        if component_ids:
            raise ValueError('select one or more known component IDs; use --list-components OWNER')
        raise ValueError('select one or more known repository names; use --list')
    if len(set(names)) != len(names):
        kind = 'component' if component_ids else 'repository'
        raise ValueError(f'duplicate {kind} selection')
    result = [row for row in manifest if row['name'] in names]
    if diagnostics.verbose:
        print(f'selected={len(result)}', file=sys.stderr)
    return result


def validate_manifest(manifest, workstation):
    """Keep public links and workstation checkouts in separate profiles.
    Parameters: manifest - converted repository records; workstation - whether this is the opt-in local profile.
    Returns: None when every repository satisfies the migration boundary.
    """
    if diagnostics.verbose:
        print(f'manifest={len(manifest)} workstation={workstation!r}', file=sys.stderr)
    names = set()
    for row in manifest:
        name = row['name']
        if name in names or not name or Path(name).name != name or name in ('.', '..'):
            raise ValueError('invalid or duplicate repository name')
        requires = row.get('install_requires', ())
        if any(dependency not in names for dependency in requires):
            raise ValueError(f'{name}: install prerequisites must precede the owner in the profile')
        for prerequisites in (row.get('setup_requires', ()), *row.get('requires', {}).values()):
            for owner, component in prerequisites:
                if owner not in names or not component:
                    raise ValueError(f'{name}: prerequisite {owner}/{component} must name an earlier owner component')
        names.add(name)
        if row.get('category') not in ('installer-support', 'linux-desktop', 'linux-development'):
            raise ValueError(f'{name}: only Linux setup-related projects belong here')
        metadata_only = row.get('kind') == 'metadata'
        if metadata_only and not row.get('dependency_only'):
            raise ValueError(f'{name}: metadata-only repositories must not be selectable')
        if not workstation and (row.get('visibility') != 'public' or row.get('kind') not in ('linked', 'metadata')):
            raise ValueError(f'{name}: private repository dependencies are not allowed')
        if row.get('source') != owner_source(name):
            raise ValueError(f'{name}: source must be its canonical public repository URL')
        if (metadata_only and row.get('installer')) or (not metadata_only and row.get('installer') != 'install.sh'):
            raise ValueError(f'{name}: metadata-only repositories cannot declare an installer; owners require install.sh')
        if not workstation and (not row.get('branch') or not row.get('github_id')):
            raise ValueError(f'{name}: missing owner installer or GitHub identity')
    if (ROOT / 'repositories').exists() or (ROOT / '.gitmodules').exists():
        raise ValueError('the hub must not contain project snapshots or Git submodules')
    if diagnostics.verbose:
        print(None, file=sys.stderr)


def inspect_registry(mode, manifest):
    """Build the selected profile's list or architecture report.

    Parameters: mode - parsed list/check selector; manifest - converted repository records.
    Returns: the validated, formatted registry report.
    """
    if diagnostics.verbose:
        print(f'mode={mode!r} manifest={len(manifest)}', file=sys.stderr)
    profile = 'local workstation checkouts' if manifest and manifest[0]['kind'] == 'local' else 'public Linux setup links'
    result = f'PASS: {profile} and external repository architecture' if mode == 'check' else '\n'.join(
        row['name'] + '\t' + row['purpose'] for row in manifest if not row.get('dependency_only'))
    if diagnostics.verbose:
        print(f'report_chars={len(result)}', file=sys.stderr)
    return result
