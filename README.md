# MT Stack — Ubuntu GNOME Workstation Installer

[![Last commit](https://img.shields.io/github/last-commit/mikaeltorni/mt_stack)](https://github.com/mikaeltorni/mt_stack/commits/master)
[![Commit activity](https://img.shields.io/github/commit-activity/m/mikaeltorni/mt_stack)](https://github.com/mikaeltorni/mt_stack/graphs/commit-activity)
[![Issues](https://img.shields.io/github/issues/mikaeltorni/mt_stack)](https://github.com/mikaeltorni/mt_stack/issues)

MT Stack is an Ubuntu GNOME workstation installer that lets users select desktop tools and coding-agent setup from separate Git repositories.

[Workstation profile](#install-the-workstation-profile) · [Linked projects](#linked-public-projects) · [FAQ](#mt-stack-faq) · [Verification](#verification-and-maintenance) · [MIT license](LICENSE.md)

## How MT Stack works

MT Stack is a small hub, not a monolithic installer. Each piece of the
workstation (base packages, coding-agent CLIs, GNOME extensions, taskbar
tools and so on) lives in its own public Git repository with its own
`install.sh`, license and tests. The hub only knows where those projects are:
`repositories.json` registers each owner's source URL, default branch and
default components, and `workstation.json` describes the full Ubuntu GNOME
desktop profile.

When you run `bash install.sh`, the hub finds or clones each selected project
as a separate checkout next to this one, then hands the work to that
project's own installer using a shared command set (`--list-components`,
`--select`, `--default`, `--detect`, `--uninstall` and friends). Existing
checkouts are reused as-is: the hub never pulls, resets or merges them, so
local changes stay yours. Cross-project prerequisites are detected first and
installed through the project that owns them only when they are missing.

Because every owner works on its own, you can either drive everything from
the hub's interactive menu or skip the hub entirely and run a single
project's `install.sh` directly; both paths use the same component IDs and
behave the same way. Start with `--dry-run` to see exactly which commands
would run before anything is installed.

## Ubuntu GNOME workstation quickstart

Clone MT Stack and preview the default workstation installation:

```bash
git clone https://github.com/mikaeltorni/mt_stack.git
cd mt_stack
bash install.sh --workstation --fetch --default --dry-run
```

List the workstation owners or inspect just the focused-window outline:

```bash
bash install.sh --workstation --list
bash install.sh --workstation --fetch --select linux_window_selection_indicator --dry-run
bash install.sh --workstation --fetch --list-components linux_window_selection_indicator
```

The preview prints the clone and installer commands for the focused-window
outline. The final command fetches its public checkout if needed and lists the
`outline` component. Use `--workstation --fetch --default` to install the
complete default profile on the supported Ubuntu desktop below.

![MT Stack previews the installer command for the focused-window outline in its separate owner checkout](docs/workstation-selection.svg)

MT Stack uses the [MIT license](LICENSE.md) and includes a
[disclaimer](DISCLAIMER.md). Each linked repository keeps its own license.

## Start

```bash
cd ~/projects/mt_stack
bash install.sh
```

Use arrows to move and Space to enable repositories; Right opens their
component selection, including nested configuration and installed-component
removal. Enter applies the selection and `q`/Escape cancels. Without a
terminal, no arguments install the selected profile's default components.
Use the workstation profile for the full Ubuntu desktop setup. The linked
profile defaults to the SSH VM, GitHub SEO, and GitHub Portfolio Scan skills.
Linux CLI Setup installs those skills from the public Programming Prompts source.

```bash
bash install.sh --list
bash install.sh --check
bash install.sh --menu --dry-run
bash install.sh --select linux_taskbar_window_count,linux_taskbar_monitor --dry-run
bash install.sh --workstation --fetch --default --dry-run
```

Missing selected repositories are cloned from their public GitHub URLs into
`~/projects/<name>`, alongside the hub. Existing checkouts are verified and reused
without pulling, switching branches, resetting or merging. Installation then runs
that external repository's own `install.sh`.

```bash
bash install.sh --projects-dir /another/projects --select linux_taskbar_window_count
bash install.sh --offline --select linux_taskbar_window_count
```

`--projects-dir PATH` chooses an external checkout parent; the
`MT_STACK_PROJECTS_DIR` environment variable supplies its default. Checkouts inside
the hub, including symlinks resolving inside it, are rejected. `--offline`
requires existing checkouts. `--dry-run` previews clone and installation actions.
The hub can still query component catalogs and installed state from existing
owners. `--help` / `-h` lists flags.

## Linked public projects

Both installer profiles expose the same 25 public owners listed below — the
24 owners from the legacy setup chain plus Linux Active Monitor Placement.
The registry also includes the [Codex token counter](https://github.com/mikaeltorni/linux_codex_token_counter_dep) as an automatic prerequisite outside the menu.
The hub clones or reuses each selected owner's checkout at the branch pinned
in the registry and runs that owner's own installer. Use
`bash install.sh --list` for the full catalog, or see the
[linked registry](repositories.json) for each source URL, immutable GitHub
ID and pinned branch. You can also browse the [repositories tagged
`mt-stack` on GitHub](https://github.com/search?q=user%3Amikaeltorni+topic%3Amt-stack+is%3Apublic+fork%3Atrue&type=repositories).
The table below includes every component, including any without the topic.

| Repository | Branch | What it does in the stack |
| --- | --- | --- |
| [`linux_installations_setup`](https://github.com/mikaeltorni/linux_installations_setup) | `master` | Base Ubuntu packages (tmux, Kitty, Node.js, build tools, GNOME tooling) that other owners' components require. |
| [`linux_installation_scripts_functions`](https://github.com/mikaeltorni/linux_installation_scripts_functions) | `master` | Shared installer framework: the component menus, runtime and helpers every owner's `install.sh` builds on. |
| [`linux_automatic_window_tiling`](https://github.com/mikaeltorni/linux_automatic_window_tiling) | `master` | GNOME extension that automatically tiles windows of the same application. |
| [`linux_taskbar_window_count`](https://github.com/mikaeltorni/linux_taskbar_window_count) | `master` | GNOME extension adding per-application window-count badges to taskbar icons. |
| [`linux_taskbar_monitor`](https://github.com/mikaeltorni/linux_taskbar_monitor) | `master` | GNOME Resource Monitor with live CPU, memory, disk and GPU metrics in the panel. |
| [`linux_taskbar_agentic_coding_cli_status_bar`](https://github.com/mikaeltorni/linux_taskbar_agentic_coding_cli_status_bar) | `master` | GNOME panel indicator for coding-agent usage and rate limits, with a tmux debug console. |
| [`linux_window_selection_indicator`](https://github.com/mikaeltorni/linux_window_selection_indicator) | `master` | GNOME extension drawing a visible outline around the focused window. |
| [`linux_active_monitor_placement`](https://github.com/mikaeltorni/linux_active_monitor_placement) | `master` | Places new windows on the monitor you are currently using. |
| [`linux_monitor_window_hotkeys`](https://github.com/mikaeltorni/linux_monitor_window_hotkeys) | `master` | GNOME extension for monitor movement, half-tiling and workspace send-mode hotkeys. |
| [`linux_hotkey_setup`](https://github.com/mikaeltorni/linux_hotkey_setup) | `master` | Desktop, workspace and window-placement keyboard shortcuts. |
| [`linux_workspaces_setup`](https://github.com/mikaeltorni/linux_workspaces_setup) | `master` | Workspace popup indicator and monitor hotkey integration. |
| [`linux_hotkey_window_tools`](https://github.com/mikaeltorni/linux_hotkey_window_tools) | `master` | Pointer-driven window move/resize hotkeys and a Kitty open-and-sort hotkey. |
| [`linux_task_workspaces`](https://github.com/mikaeltorni/linux_task_workspaces) | `master` | Named task workspaces with saved layouts; bootstraps Rust for the native monitor, hotkey and workspace helpers. |
| [`linux_configuration_setup`](https://github.com/mikaeltorni/linux_configuration_setup) | `master` | GNOME, Kitty and tmux settings plus taskbar favorites, including Dash-to-Panel. |
| [`linux_luks_configuration`](https://github.com/mikaeltorni/linux_luks_configuration) | `master` | Opt-in LUKS tools and explicitly selected encrypted-volume provisioning. |
| [`linux_codex_claude_code_setup`](https://github.com/mikaeltorni/linux_codex_claude_code_setup) | `master` | Installs the coding-agent CLIs (Codex, Claude Code, Cline, Grok, Qwen, OpenRouter, OpenCode, Vibe) and the Programming Prompts skills; the linked profile's default owner. |
| [`codex`](https://github.com/mikaeltorni/codex) | `main` | Public Codex fork: native CLI and Code Mode host build with fork-specific usage-limit features. |
| [`programming_prompts`](https://github.com/mikaeltorni/programming_prompts) | `master` | Programming Prompts policies, plugins and skills; the source deployed for coding-agent CLIs and Cursor. |
| [`linux_programming_setup`](https://github.com/mikaeltorni/linux_programming_setup) | `master` | Cursor editor, extensions and programming skills. |
| [`linux_coding_agents_status_bar`](https://github.com/mikaeltorni/linux_coding_agents_status_bar) | `master` | Terminal status lines showing coding-agent CLI usage and limits. |
| [`linux_kitty_terminal_description`](https://github.com/mikaeltorni/linux_kitty_terminal_description) | `master` | Kitty tab/window title summaries and conventional commit-subject generation. |
| [`linux_lmstudio_local_agents`](https://github.com/mikaeltorni/linux_lmstudio_local_agents) | `master` | LM Studio app, local model serving and model selection. |
| [`linux_codex_claude_code_tts_announcements`](https://github.com/mikaeltorni/linux_codex_claude_code_tts_announcements) | `master` | Standalone speech engine and spoken notifications for coding-agent events. |
| [`linux_agent_command_center`](https://github.com/mikaeltorni/linux_agent_command_center) | `master` | Optional coding-agent command center: session tracker, monitoring and launch wrappers. |
| [`linux_keyboard_workflows`](https://github.com/mikaeltorni/linux_keyboard_workflows) | `master` | Optional hotkey automation and agent-linked notes; installs after Agent Command Center. |

The `Branch` column is the remote branch the hub clones; for most owners it is
their default branch, while Linux Active Monitor Placement and Monitor Window
Hotkeys currently pin feature branches.

### Documentation map

Every owner's `README.md` now carries a full user guide: quick start, the
installer component menu, configuration reference (gsettings keys, environment
variables, config files), the command-line reference, verification steps, and
an FAQ/troubleshooting section. Start from each repository's README and use
these sections:

| Repository | Where to read about installing | Where to read about configuring and using |
| --- | --- | --- |
| [`linux_installations_setup`](https://github.com/mikaeltorni/linux_installations_setup) | Quick start; Component selection | Package contents per component; Detect, reconfigure, and uninstall |
| [`linux_installation_scripts_functions`](https://github.com/mikaeltorni/linux_installation_scripts_functions) | Bash installer component framework quickstart | How a repository uses it; Installing this repository as modules |
| [`linux_automatic_window_tiling`](https://github.com/mikaeltorni/linux_automatic_window_tiling) | Install the GNOME Shell Window Tiling Extension | Configure: Runtime settings reference, Environment variables |
| [`linux_taskbar_window_count`](https://github.com/mikaeltorni/linux_taskbar_window_count) | Install the window-count extension | Customize badges at runtime; Environment variables; Rust helper command |
| [`linux_taskbar_monitor`](https://github.com/mikaeltorni/linux_taskbar_monitor) | Installation; Development workflow | `rm-monitor` subcommands; Configuration (env vars) |
| [`linux_window_selection_indicator`](https://github.com/mikaeltorni/linux_window_selection_indicator) | Install | Live pointer controls; Settings reference; Verification |
| [`linux_active_monitor_placement`](https://github.com/mikaeltorni/linux_active_monitor_placement) | Quick start; Install | Verify; FAQ |
| [`linux_monitor_window_hotkeys`](https://github.com/mikaeltorni/linux_monitor_window_hotkeys) | Install; Options | Full shortcut reference; Settings; D-Bus interface; Environment variables |
| [`linux_hotkey_setup`](https://github.com/mikaeltorni/linux_hotkey_setup) | Installation | Configuration: Default hotkey map, Full gsettings reference |
| [`linux_workspaces_setup`](https://github.com/mikaeltorni/linux_workspaces_setup) | Quick start | Default hotkeys; Configure extension workspace mappings; Helper commands |
| [`linux_hotkey_window_tools`](https://github.com/mikaeltorni/linux_hotkey_window_tools) | Installation; Selecting components | Configuration: `hwt-tools` CLI reference, hotkey choices |
| [`linux_task_workspaces`](https://github.com/mikaeltorni/linux_task_workspaces) | Quick start | `tws` command reference; Keyboard shortcuts and gsettings; Environment variables |
| [`linux_configuration_setup`](https://github.com/mikaeltorni/linux_configuration_setup) | Installation | GSettings keys written; Environment variables; System files and user units |
| [`linux_luks_configuration`](https://github.com/mikaeltorni/linux_luks_configuration) | Safety model | Using the encrypted volume; Disposable-VM usage; FAQ |
| [`linux_codex_claude_code_setup`](https://github.com/mikaeltorni/linux_codex_claude_code_setup) | Quick start for Codex and Claude Code | Configuration; CLI usage and examples; Choosing a Codex installation source |
| [`codex`](https://github.com/mikaeltorni/codex) | Upstream Codex CLI quickstart | Goal shortcuts; Fork usage-limit recovery; Fork configuration reference |
| [`programming_prompts`](https://github.com/mikaeltorni/programming_prompts) | Installation and usage | Plugins; Direct Skills; Standalone skill installation |
| [`linux_programming_setup`](https://github.com/mikaeltorni/linux_programming_setup) | Installation | Configuration variables; Installed helper commands; Managing extensions |
| [`linux_coding_agents_status_bar`](https://github.com/mikaeltorni/linux_coding_agents_status_bar) | Installation | `status-bar-tools` command reference; per-agent segment docs |
| [`linux_taskbar_agentic_coding_cli_status_bar`](https://github.com/mikaeltorni/linux_taskbar_agentic_coding_cli_status_bar) | Installation | `agentic-cli-status` command reference; Configuration reference (config.json, env) |
| [`linux_kitty_terminal_description`](https://github.com/mikaeltorni/linux_kitty_terminal_description) | Install | `kitty-terminal-description` subcommand reference; Environment variables |
| [`linux_lmstudio_local_agents`](https://github.com/mikaeltorni/linux_lmstudio_local_agents) | Install | Components; Environment variables; Configuration files and services |
| [`linux_codex_claude_code_tts_announcements`](https://github.com/mikaeltorni/linux_codex_claude_code_tts_announcements) | Quick start; Installing Linux TTS hooks | Configuration (voices, playback, env vars); `agent-tts` CLI |
| [`linux_agent_command_center`](https://github.com/mikaeltorni/linux_agent_command_center) | Installation (standalone or via Mt_stack) | Usage; `acc` subcommand reference |
| [`linux_keyboard_workflows`](https://github.com/mikaeltorni/linux_keyboard_workflows) | Install | Run; Architecture; Hotkeys; env reference and default bindings |
| [`repo_seo_optimization`](https://github.com/mikaeltorni/repo_seo_optimization) | Quickstart | Operating model; `check_scorecards.py` flag reference; scorecard format |

### How the projects work together

[Programming Prompts](https://github.com/mikaeltorni/programming_prompts) supplies
the skills, Linux CLI Setup installs them for Codex and Claude, and Programming
Setup installs them for Cursor. The Codex fork provides the independently
selectable coding runtime.

The three desktop projects are parallel GNOME enhancements: tiling arranges
windows, window-count badges show how many are open, and the monitor reports
system resources. They share the desktop environment, not a dependency on one
another. Select any combination to build the workspace you want.

`mt_stack` ties these projects together at installation time through its selection
menu and registry. It is not a shared background service or runtime dependency;
the owners keep their own installers, configuration, licenses and releases.

`repositories.json` records each public URL, immutable GitHub ID, owner default
branch and installer entrypoint. There are no project snapshots or submodules.
Owner fixes live in those repositories, not in this hub.

[Linux CLI Setup](https://github.com/mikaeltorni/linux_codex_claude_code_setup)
is available through the workstation profile as an optional selection. The
hub and standalone owners use a generated installer support package maintained
by the framework repository. The original `installation_scripts` chain
remains available separately.

### Install a component with prerequisites

Select the dependent component normally. Mt_stack checks the installed base,
adds only missing prerequisite components, and runs them before the
dependent. If the base is already installed, the dependent still runs.
If the base cannot be installed or verified, the dependent action stops.
Use `--dry-run` to preview the hub commands. `--offline` requires existing checkouts for any owners the
installer still needs.

```bash
bash install.sh --select linux_codex_claude_code_tts_announcements --components codex_notify
bash install.sh --workstation --select linux_workspaces_setup --components workspace_send_mode --dry-run
```

The Codex hook's installer reuses Codex on PATH or in `~/.local/bin`.
Otherwise it provisions Codex through Linux CLI Setup before writing the hook.
To install speech alone, select `engine,speech_runtime`. The TTS hook
installer also checks the matching CLI for Claude Code, Cline, and Grok.
The workstation profile prepares tmux for terminal workspace and tracker
components, and Monitor Window Hotkeys for placement tiling and workspace send
mode.

Linked TUI displays and local usage monitors check their matching
CLIs. The linked profile supplies Kitty for the title integration and tmux
for the taskbar debug console. It invokes only the required Ubuntu package
component. The workstation profile also supplies Kitty for terminal settings
and the open-and-sort hotkey.


## Install the workstation profile

Use this profile from an existing Ubuntu GNOME desktop with Git, Python 3
and sudo access. The default profile uses 13 public owner repositories and
the public Programming Prompts source.

```bash
bash install.sh --workstation --list
bash install.sh --workstation --fetch --default --dry-run
bash install.sh --workstation --fetch --default
bash install.sh --workstation --detect
```

The hub clones missing owners at their remote default branches and reuses
existing checkouts with the expected origin. Without `--fetch`, all
selected owners must already be present. Use `--projects-dir PATH` if they
are somewhere other than `~/projects`. All 25 owners in this profile are
public. Individual owners can download packages and assets during installation.

Linux CLI Setup looks for Programming Prompts under the selected checkout
parent. Agent Command Center looks there for the window selection indicator.
Linux Configuration Setup reads favorite metadata from the Linux Installations
Setup checkout under that parent. Use `PROGRAMMING_PROMPTS_DIR`,
`WINDOW_SELECTION_INDICATOR_DIR`, or `LIS_INSTALL_SH` to override those paths.

`--default` installs base Ubuntu packages first. Task Workspaces provisions
Rust before the native monitor, hotkey and workspace helpers. The hub
installs Cursor before GNOME configuration so the `favorites` component can
pin its launcher. That component also pins installed default apps such as
Kitty and Files and preserves unrelated pins. The `dash_to_panel` component
installs a bottom Dash-to-Panel taskbar and disables Ubuntu Dock. The
[workstation profile](workstation.json) lists the exact components. Cursor
skills use the workstation registry and the public `programming_prompts`
source.

The workstation profile also selects `new_window_focus`. It sets GNOME’s
`focus-new-windows` preference to `strict` so you can keep typing in the
current app when a new window opens, including an agent terminal. You can
still switch windows with Alt+Tab or a click. To apply only this setting,
use the `new_window_focus` command below.

Run the hub as the desktop user. It calls sudo for base packages, the Cursor
system package, and selected LUKS operations. Cursor extensions and skills
are configured under the desktop user's account. The hub suppresses owner
reboot requests. Use an X11 session for X11-specific shortcuts and follow the
owners' activation guidance for new GNOME extensions.

```bash
bash install.sh --workstation --menu
bash install.sh --workstation --list-components linux_configuration_setup
bash install.sh --workstation --select linux_installations_setup,linux_configuration_setup --dry-run
bash install.sh --workstation --select linux_configuration_setup --components dark_mode
bash install.sh --workstation --select linux_configuration_setup --components new_window_focus
bash install.sh --workstation --reconfigure linux_configuration_setup --components favorites
bash install.sh --workstation --reconfigure linux_configuration_setup --components dash_to_panel
bash install.sh --workstation --fetch --select linux_codex_claude_code_setup,linux_agent_command_center
```

Install the default workstation profile first for tmux and the focused-window
outline. A directly selected optional owner runs its defaults unless you
specify `--components`. The `--configure`, `--export-selection`,
`--reconfigure`, and `--uninstall` commands use the selected profile.
`--all` explicitly selects every owner and its components. Use `--dry-run` to
preview the selection.

The default profile was installed and run again on Ubuntu 24.04.5 with GNOME
46 on X11. The VM detected 52 of 53 default components, with the pointer Back
button tiler skipped because the virtual mouse lacks that button. All nine
stack-managed extensions were active after the X11 Shell reload. The two
optional agent owners were verified for command routing.

A later X11 verification recorded 54 of 54 defaults with the bottom taskbar
selected, including the pointer Back-button tiler with a virtual Back button.
The panel displayed live Resource Monitor metrics and the Terminal window
count. See the [migration audit](MIGRATION.md#bottom-taskbar-verification-on-2026-11-26).

With favorites added, a fresh Ubuntu 24.04.5 GNOME 46 X11 session installed
all 55 workstation defaults. The live check confirmed all eight default
launchers and five Cursor extensions. The session also installed all three
linked defaults. See the [fresh installation audit](MIGRATION.md#fresh-workstation-and-favorites-verification-on-2026-11-27).

### Install Agent Command Center and Linux Keyboard Workflows

Both are public, opt-in owners available in either profile.

```bash
bash install.sh --select linux_agent_command_center --dry-run
bash install.sh --list-components linux_keyboard_workflows
bash install.sh --workstation --fetch --select linux_keyboard_workflows
```

Agent Command Center (ACC) runs independently. Selecting Linux Keyboard Workflows
in the menu or with `--select` reuses ACC when its shared API is installed.
Otherwise the stack installs ACC first using its defaults. If you select both
owners explicitly, the stack applies the chosen ACC components before Keyboard
Workflows. `--offline` uses existing checkouts. The successor retains the
`pa` command and existing service identifiers.

Both profiles check for `~/.local/bin/linux_codex_token_counter.py` before
installing ACC. On a clean system the hub fetches the counter when fetching
is enabled, runs only `--select token_counter` and verifies installation
before starting ACC. Offline installation needs the sibling checkout if
the counter is missing. ACC checks both the rollout and Git activity APIs.

The hub passes the counter, CLI setup, focused-window indicator and
Programming Prompts paths under `--projects-dir` to ACC. Its installer
accepts `CODEX_TOKEN_COUNTER_DIR`, `CODEX_CLAUDE_SETUP_DIR`,
`WINDOW_SELECTION_INDICATOR_DIR` and `PROGRAMMING_PROMPTS_DIR`.

### Google Antigravity through ACC

Install the native CLI and ACC tracker from their local owner checkouts.

```bash
bash install.sh --select linux_codex_claude_code_setup --components antigravity_cli
bash install.sh --select linux_agent_command_center --components agent_tracker
acc pp enable --aa --v2 --skill workflow
aa "Review the current changes"
```

`ag` is an alias for `aa`. Use `acc pp enable --aa --v2 --skill NAME` to apply
additional Programming Prompts skills. The native CLI handles first-time
Google sign-in. ACC reports tracked runs with `acc status` and measures token
deltas and active intervals from Antigravity's interactive status updates.

ACC requires Node.js 22 with npm. Both profiles reuse a matching runtime on
your path. If it is
missing, the stack runs the base installer's `nodejs` component with sudo and
verifies the runtime before starting the selected owner. If you use `--offline`
and need Node.js, place a Linux Installations Setup checkout with the `nodejs`
component under `--projects-dir` before applying the selection. The flag
controls checkout fetching. The base package installer needs network access
to download Node.js when it is missing.

## Related Linux setup projects

The [workstation profile](workstation.json) lists the standard desktop
component selections. The [linked registry](repositories.json) defaults to
three CLI setup skills. Both profiles expose the same external Git owners
with different defaults. Migration and
earlier VM results are recorded in [MIGRATION.md](MIGRATION.md).

Every owner in the [table above](#linked-public-projects) is available in
both profiles and is briefly explained there. Select one individually in the
menu or with `--select`; each project also has its own standalone
`install.sh` and README.

For example, list the shared framework's components, then install its menu
and runtime:

```bash
bash install.sh --workstation --fetch --list-components linux_installation_scripts_functions
bash install.sh --workstation --fetch --select linux_installation_scripts_functions --components menu,runtime
```

For standalone use, clone the linked project, enter its checkout, and run
`bash install.sh --list-components` or `bash install.sh --select ID,...`.
For LUKS tools alone, select `cryptsetup_tools`. MT Stack uses sudo for selected
LUKS operations and preserves the owner's device and confirmation settings.
For `encrypted_volume`, follow the owner's
[device and confirmation instructions](https://github.com/mikaeltorni/linux_luks_configuration#readme).
For unattended provisioning, set `LUKS_PASSPHRASE_FILE` to a disposable
mode-0600 file containing the passphrase. The hub forwards the file path
through sudo. The owner destroys the file after use, so keep the original
secret separately and provide a fresh copy for each run. Unmount and close
the test volume before repeating provisioning.
Set `LUKS_TARGET_DEVICE` when detecting the encrypted-volume component.

## Select components centrally or use an owner directly

```bash
bash install.sh --offline --workstation --list-components linux_window_selection_indicator
bash install.sh --offline --workstation --select linux_window_selection_indicator --components outline --dry-run
bash install.sh --offline --configure linux_taskbar_monitor
```

The hub's complete interface is:

| Form | Behavior |
| --- | --- |
| `bash install.sh`, `--menu` | Shared repository/component selection; no arguments use defaults without a terminal. |
| `--help`, `-h` | Print usage. |
| `--list`, `--check` | List registry entries or validate the public Linux registry. |
| `--default`, `--all` | Install default repositories or every component of every owner. |
| `--select OWNER,...` | Install the named owners and required components. |
| `--components ID,...` | Select exact component IDs for a single selected owner. |
| `--components OWNER=ID,...` | Repeat this option to give multiple owners different exact selections. |
| `--list-components OWNER` | Query one owner's component catalog. |
| `--configure OWNER` | Open the owner's menu. Owners with declared cross-repository requirements use the hub's dependency-aware menu. |
| `--detect` | Print `OWNER<TAB>ID<TAB>installed` or `absent`. |
| `--export-selection` | Export registry defaults in the shared master JSON schema; does not apply them. |
| `--reconfigure OWNER,...` | Reapply specified components, or each owner's currently installed components. |
| `--uninstall OWNER,...` | Remove specified components, or each owner's currently installed components. |

MT Stack sets `INSTALLER_NO_REBOOT=1` and `ISC_NO_REBOOT=1` when it runs an
owner action or opens an owner menu. This follows the original setup chain's
child installer convention.

```bash
bash install.sh --offline --select linux_taskbar_window_count,linux_taskbar_monitor \
  --components linux_taskbar_window_count=workspace_scope \
  --components linux_taskbar_monitor=rm_refresh_interval --dry-run
bash install.sh --offline --workstation --reconfigure linux_window_selection_indicator --components outline --dry-run
bash install.sh --offline --workstation --uninstall linux_window_selection_indicator --components outline --dry-run
bash install.sh --offline --detect
bash install.sh --offline --export-selection
```

Use `--list-components OWNER` for each owner's current IDs. All actions
support `--projects-dir PATH`, `--offline` and `--dry-run`. Dry-run prints
commands; existing owners may be queried to validate their component IDs and
installed state. A dry-run `--detect` or `--export-selection` reports the
existing owners on stdout and sends missing checkout clone previews to stderr.
An explicit `--components OWNER=` preserves an empty selection, including
owner-defined core-only installation. Empty uninstall is a no-op. With no
installed components, maintenance performs no action. The hub rejects malformed,
duplicate, and unknown IDs before running any planned action. An unknown
component ID points to `--list-components OWNER`.

Some published owner checkouts mark their bundled
`.installer-support/safe_system_action.sh` executable during catalog queries.
This can show up as a mode change in `git status`, including after a dry run.

The shared menu and CLI call the same owner actions with the same component
IDs. Nested configuration remains in each owner. Some actions cannot be reversed:
when an owner only clears a receipt, uninstall does not remove its packages or
undo its settings. Check that owner's README for exact removal ownership.


Each linked project remains independently usable, with no hub checkout required:

```bash
bash ~/projects/linux_codex_claude_code_setup/install.sh --list-components
bash ~/projects/codex/install.sh --select codex_cli
bash ~/projects/linux_automatic_window_tiling/install.sh
```

Read each owner's README and `bash install.sh --help` for its full interface.
The Codex fork's `codex_cli` component builds Codex and
`codex-code-mode-host` directly. Linux CLI Setup manages installs of the public
Programming Prompts content for coding-agent CLIs.

## Requirements and behavior

**Tested on:** Ubuntu 24.04.5 LTS (x86_64) with GNOME Shell 46 on X11 — the default
workstation profile was installed twice on that VM.

The hub needs Git, Bash and Python 3.11 or newer. Public cloning needs network
access; it does not require private GitHub credentials. Owners declare their own
requirements. GNOME projects target Ubuntu 24.04 / GNOME 46. Building Codex needs
Rust/Cargo, a C compiler, CMake and pkg-config, plus public build-artifact downloads.
A complete native build can take substantial time and disk space.

Run without sudo for user-mode setup. The hub forwards sudo runs to `SUDO_USER`
before cloning or installing. Owner installers report system prerequisites and
keep user files in the target home. Desktop activation follows the selected Linux
configuration policy; VM verification installed the native fork and activated the extensions in the
VM; the host desktop and agent runtimes were not redeployed.

`--list`, `--check`, `--menu`, `--default`, `--select`, `--list-components`, and
`--configure` are mutually exclusive modes. `--components` belongs with an
installation selection of exactly one owner; combining it with `--list`,
`--check`, `--list-components` or `--configure` is rejected before any owner runs.
All installation selections are validated before any owner installs. A child failure stops the run; earlier
successful owners are retained. Success and cancellation return 0; invalid
selections, checkout failures and child errors return 2.

`--check` checks the local registry and hub architecture. It does not query live
GitHub visibility or prove that unpublished owner commits are available remotely.
The registry's public status must be reverified when adding or updating links.

## MT Stack FAQ

### Which Ubuntu desktop was tested?

The default workstation profile was installed twice on Ubuntu 24.04.5 with
GNOME Shell 46 on X11. For other Ubuntu releases, GNOME versions and Wayland,
check the support notes in each owner's repository.

### How do I preview the default workstation install?

Run `bash install.sh --workstation --fetch --default --dry-run` from the hub
checkout. It prints the clone and installer commands and leaves the planned
installation unapplied.

### Does the default workstation profile need a GitHub login?

All owner repositories and the Programming Prompts source are public.
Individual coding providers may still require their own login.

### Does MT Stack update repositories I already cloned?

MT Stack checks the origin of each existing checkout and uses its current
files. Update an owner's checkout separately when you want a newer version.

Use the current GitHub repository name for each checkout directory. MT Stack
can reuse a recognized origin from the former Agent Command Center or
status-bar directory, but it does not rename the checkout. Before moving a
checkout, [verify its GitHub identity and local worktrees](https://github.com/mikaeltorni/repo_seo_optimization#verify-a-renamed-checkout).
The [migration record](MIGRATION.md#canonical-checkout-names-on-2026-12-08)
lists the current names and distinguishes the two hub repositories.

### Can I install a single GNOME component?

Use `--list-components OWNER` to find its ID, then pass
`--select OWNER --components ID`. Add `--workstation` if the owner is in the workstation
profile and `--fetch` if its checkout needs to be cloned.

### How do I install the Programming Prompts skills from GitHub?

Use [Linux CLI Setup](https://github.com/mikaeltorni/linux_codex_claude_code_setup)
to install the public prompt source for supported coding-agent CLIs. To preview
installing the SSH VM skill, list the CLI Setup components and select its ID:

```bash
bash install.sh --workstation --fetch --list-components linux_codex_claude_code_setup
bash install.sh --workstation --fetch --select linux_codex_claude_code_setup --components skill-ssh-vm --dry-run
```

Cursor skill deployment is handled by [Programming Setup](https://github.com/mikaeltorni/linux_programming_setup).

## Codex fork differences

The public fork adds usage-limit auto-resume with a visible reset countdown,
Goal composer shortcuts (**Alt+G** to toggle `/goal`, **Alt+Shift+G** to resume an
eligible Goal), and the configurable `features.luna_reserve_auto_switch=false`
opt-out from automatic GPT Reserve switching. These are fork-specific features.

The locally prepared installer builds the selected checkout and its Code Mode
companion together, using the fork's own V8 artifact resolver. It never pulls or
changes the fork's branch. Local image-prompt ordering improvements are ahead of
the published source at this audit and are not promised by a fresh public clone.
Codex retains its Apache-2.0 license.

## Verification and maintenance

The latest Ubuntu 24.04.5 GNOME 46 X11 run used `ssh -T` for remote commands.
The [Ubuntu rerun record](MIGRATION.md#no-tty-ubuntu-rerun-on-2026-11-26)
lists the workstation, optional owner, and live desktop checks.

```bash
bash tests/run_tests.sh
```

The hub suite uses real Git fixture clones and external checkouts to verify
clone/reuse, offline rejection, path/origin checks, dry runs, terminal menus,
component routing, rejection preserving state, and the `master` branch contract.
All five real local owners were also queried through the hub in offline mode.
On 2026-10-23, all five owners were installed together on an Ubuntu 24.04.5
live VM with GNOME 46 on X11, using exact locally committed external checkouts.
Every owner passed repeated installation and invalid-component rejection. All
five menus opened and cancelled through the hub; each non-Codex menu also
applied a real selected component.

Both skill harnesses received 11 source-identical native skills. The desktop
extensions were active: both tiling shortcuts placed and cycled three real
windows, badges showed correct workspace counts, and Resource Monitor displayed
live metrics and its process popup. Owner checks passed 101 tiling Python tests,
195 badge installer assertions plus Node/Rust tests, and the monitor's full
`scripts/check.sh` suite including 44 Python tests.

Codex and its Code Mode companion were built from source on the VM (first
release build: 34 minutes), installed repeatedly, and checked in a sanitized
fresh login shell and the already-open desktop terminal. `codex --version`
reported `0.162.1`; the native Code Mode IPC opened a session, evaluated
`6 * 7` to `42`, and closed successfully. The Reserve-switch opt-out was also
verified through `codex features list`. Authenticated model requests and actual
usage-limit/reset events were not exercised.

Use these saved runners **inside a disposable Ubuntu GNOME VM**, after installing
the owners' documented prerequisites and checking out the prepared owner commits:

```bash
bash tests/check_vm_limits.sh
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh discovery
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-desktop
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-codex
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-all
MT_STACK_VM_TEST=1 python3 tests/check_vm_menu_apply.py
# Code Mode needs python3-venv and the checked-out Codex protocol schema.
python3 -m venv "$HOME/mt-stack-checks"
source "$HOME/mt-stack-checks/bin/activate"
python3 -m pip install grpcio-tools==1.86.1
MT_STACK_VM_TEST=1 python3 tests/check_vm_code_mode.py
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh installed
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh workstation-panel
MT_STACK_VM_TEST=1 MT_STACK_PROJECTS_DIR="$HOME/projects" bash tests/check_vm_stack.sh workstation-installed
```

`discovery` runs hub tests, real owner menus, component discovery/export and
invalid-selection checks. `install-desktop` and `install-codex` install twice;
`install-all` runs coding-agent setup, Codex, tiling, window counts and
Resource Monitor once. For the entire workstation,
preview `bash install.sh --workstation --offline --all --dry-run` with all
registered checkouts present, then use
`MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-workstation` once
the disposable targets and required inputs are ready. This
includes the opt-in encrypted volume described above. `installed` checks default
component detection, exact skills, executable receipts, active extensions,
Code Mode IPC and fresh-login PATH. `workstation-panel` checks Dash-to-Panel,
Ubuntu Dock, the login reapply service, the window-count extension, Resource
Monitor, and the bottom-only work area on every workspace. Run it from a
single-display X11 VM with `xdotool` and `xprop`. `workstation-installed` adds
the complete profile state check, active desktop extensions and services,
live favorites and the installed Cursor extension list. Run it after the
default installation and X11 Shell activation. Use a Back-button mouse or
virtual equivalent for the pointer tiler, and set `MT_STACK_PROJECTS_DIR`
to the parent containing the exact installed owner checkouts.

The VM install phases require flock, a systemd user session and cgroup v2
memory controls. They reject concurrent runner installs for the same user,
disable installer reboots and use one Cargo job with release debug info and LTO
off, optimization level 1 and 16 codegen units. Each scope has an 8 GiB hard
memory limit. The full workstation uses a 7.5 GiB soft limit and up to 2 GiB
of swap to accommodate live USB package writes. Other install phases use a
6 GiB soft limit and up to 1 GiB of swap. These limits apply only through
the VM runner. Provide swap and writable build storage separately (tested with
16 GiB RAM, 3 GiB swap and a 48 GiB scratch disk). `check_vm_limits.sh`
verifies the actual limits and locking using a temporary installer fixture.

The runners do not activate newly installed extension code: follow
the desktop activation procedure before `installed`.

This is evidence for the tested Ubuntu/X11 environment, not all GNOME versions,
Wayland, hardware configurations or authenticated agent workflows. Owner fixes
remain local until explicitly published.

### Final local audit

The VM used above no longer exists. The final follow-up reran the local hub and
all five owners' relevant installer checks without contacting it. The fresh
checks passed, including 102 tiling Python tests, 35 badge Node tests and 195
badge installer assertions, and the monitor's 166 Rust and 44 Python tests.
Codex's installer checks use a mocked build; its full native build and GUI checks
remain historical VM results.

The audit fixed ignored hub component options, tiling test fixtures traversing
broken editor-skill symlinks, and monitor malformed trailing arguments reaching
downloads before rejection. The hub regression runs in `bash tests/run_tests.sh`;
the monitor regression is `python3 tests/check_argument_arity.py` in that owner's
checkout. These final changes were verified locally, without a fresh VM run.

Follow [AGENTS.md](AGENTS.md) when adding an owner. The [migration audit](MIGRATION.md)
records historical test revisions and the external checkout contract.

## Maintained installer support

Owners include a generated MIT library package with provenance and per-file
hashes, or a compatible native adapter. A clean owner checkout does not need a
private framework clone, a private sibling or a populated cache to expose its
menu and component CLI. Explicit development overrides remain supported.
Project-specific model, compiler, provider and desktop dependencies still apply.

The hub owns registration, external checkout discovery/clone/reuse and routing.
The original `installation_scripts` orchestrator remains a separate supported
consumer. The hub suite covers terminal selection, query and lifecycle routing,
and rejection without changing installed state. See the
[VM verification record](MIGRATION.md#ubuntu-vm-verification-on-2026-11-26)
for the tested workstation, skill, and encrypted-volume paths.

[Repository SEO Optimization](https://github.com/mikaeltorni/repo_seo_optimization) is a Mt_stack maintenance repository. Its scorecards and publication evidence are in scope for stack review. It has no selectable installer components.
