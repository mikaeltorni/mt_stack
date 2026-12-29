"""Name the hub root and the owners with special routing."""
from pathlib import Path
import sys

from hub import diagnostics

ROOT = Path(__file__).resolve().parents[1]
ACC_OWNER = 'linux_agent_command_center'
ACC_INSTALL_CHECKOUTS = {
    'CODEX_CLAUDE_SETUP_DIR': ('linux_codex_claude_code_setup', 'install.sh'),
    'WINDOW_SELECTION_INDICATOR_DIR': ('linux_window_selection_indicator', 'install.sh'),
    'PROGRAMMING_PROMPTS_DIR': ('programming_prompts', 'scripts/global_instructions.py'),
}
LUKS_OWNER = 'linux_luks_configuration'


def owner_source(name):
    """Build the canonical public URL of one owner repository.

    Parameters: name - converted repository name.

    Returns: the GitHub URL without a .git suffix.
    """
    if diagnostics.verbose:
        print(f'name={name!r}', file=sys.stderr)
    result = 'https://github.com/mikaeltorni/' + name
    if diagnostics.verbose:
        print(result, file=sys.stderr)
    return result
