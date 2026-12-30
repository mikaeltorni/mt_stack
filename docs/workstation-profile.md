# MT Stack Workstation Profile Reference

What the Ubuntu GNOME workstation profile installs, how to change single components, and how the optional coding-agent projects fit in.

[Back to the MT Stack README](../README.md)

## Workstation profile details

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
Setup checkout under that parent. Cursor skills use `PGS_PROJECTS_DIR`,
`PGS_PROGRAMMING_PROMPTS_DIR`, and `PGS_CURSOR_SKILLS_REPOS`; their legacy
aliases are `PROJECTS_DIR`, `PROGRAMMING_PROMPTS_DIR`, and
`CURSOR_SKILLS_REPOS`. For other paths, use `PROGRAMMING_PROMPTS_DIR`,
`WINDOW_SELECTION_INDICATOR_DIR`, or `CFG_LIS_INSTALL_SH`. The older
`LIS_INSTALL_SH` name remains accepted as a compatibility alias. These
overrides apply to the public and workstation profiles.

`--default` installs base Ubuntu packages first. Task Workspaces provisions
Rust before the native monitor, hotkey and workspace helpers. The hub
installs Cursor before GNOME configuration so the `favorites` component can
pin its launcher. That component also pins installed default apps such as
Kitty and Files and preserves unrelated pins. The `dash_to_panel` component
installs a bottom Dash-to-Panel taskbar and disables Ubuntu Dock. The
[workstation profile](../workstation.json) lists the exact components. Cursor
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
count. See the [migration audit](../MIGRATION.md#bottom-taskbar-verification-on-2026-11-26).

With favorites added, a fresh Ubuntu 24.04.5 GNOME 46 X11 session installed
all 55 workstation defaults. The live check confirmed all eight default
launchers and five Cursor extensions. The session also installed all three
linked defaults. See the [fresh installation audit](../MIGRATION.md#fresh-workstation-and-favorites-verification-on-2026-11-27).

## Install Agent Command Center and Linux Keyboard Workflows

Both are public, opt-in owners available in either profile.

```bash
bash install.sh --select linux_agent_command_center --dry-run
bash install.sh --list-components linux_keyboard_workflows
bash install.sh --workstation --fetch --select linux_keyboard_workflows
```

Agent Command Center (ACC) runs independently. Selecting Linux Keyboard Workflows
in the menu or with `--select` reuses ACC when its installed
`worktree_behind.py` accepts the lag calculation and cache calls used by Notes.
The hub reads the declarations for the lag calculation, cache constructor and
cache methods without running the Python module. It checks again before starting
Keyboard Workflows and stops if the cache is still missing or incompatible.
Otherwise the stack installs ACC first using its defaults. If you select both
owners explicitly, the stack applies the chosen ACC components before Keyboard
Workflows. `--offline` uses existing checkouts. The successor retains the
`pa` command and existing service identifiers.

Both profiles check for `~/.local/bin/linux_codex_token_counter.py` before
installing ACC. On a clean system the hub fetches the counter when fetching
is enabled, runs only `--select token_counter` and verifies installation
before starting ACC. Offline installation needs the sibling checkout if
the counter is missing or outdated. The hub requires an executable script
that defines both the rollout and Git activity functions. A stale installation
receipt cannot override a failed check.

The hub passes the counter, CLI setup, focused-window indicator and
Programming Prompts paths under `--projects-dir` to ACC. Its installer
accepts `CODEX_TOKEN_COUNTER_DIR`, `CODEX_CLAUDE_SETUP_DIR`,
`WINDOW_SELECTION_INDICATOR_DIR` and `PROGRAMMING_PROMPTS_DIR`.

## Google Antigravity through ACC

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

## LUKS encrypted volumes

For LUKS tools alone, select `cryptsetup_tools`. MT Stack uses sudo for selected
LUKS operations. For `encrypted_volume`, read the owner's
[device and confirmation instructions](https://github.com/mikaeltorni/linux_luks_configuration#readme)
first: provisioning can erase the target device.

For unattended provisioning, run the `linux_luks_configuration` installer directly.
Its settings use the `LKS_` prefix (for example `LKS_TARGET_DEVICE` and
`LKS_PASSPHRASE_FILE`), and the hub forwards these to the owner through `sudo`.

## Component dependencies

Arrows run from a prerequisite to the component that needs it. Each branch
applies only when you select its dependent. The hub reuses detected bases,
installs missing ones and stops the dependent if verification fails.

### Desktop and terminal

```mermaid
flowchart LR
    monitor_window_hotkeys --> window_placement_tiling
    monitor_window_hotkeys --> workspace_send_mode
    terminal --> kitty_defaults
    terminal --> kitty_remote_control
    terminal --> open_kitty_sort_hotkey
    tmux --> tmux_defaults
    tmux --> task_workspaces
    tmux --> tmux_console
    tmux --> agent_tracker
```

[Linux Installations Setup](https://github.com/mikaeltorni/linux_installations_setup)
provides the terminal, tmux and Node.js. [Monitor Window Hotkeys](https://github.com/mikaeltorni/linux_monitor_window_hotkeys)
provides the shared window actions.

### Agent setup and status displays

```mermaid
flowchart LR
    nodejs --> ACC["Agent Command Center setup"]
    token_counter --> ACC
    ACC --> Keyboard["Keyboard Workflows"]
    nodejs --> cline_cli
    cline_cli --> cline_tui
    codex_cli --> codex_tui
    codex_cli --> nvidia_tui
    codex_cli --> codex_monitor
    claude_code --> claude_tui
    claude_code --> claude_code_monitor
    claude_code --> claude_hook
    grok_cli --> grok_tui
    grok_cli --> grok_monitor
    qwen_cli --> qwen_tui
    openrouter_cli --> openrouter_tui
    opencode_cli --> opencode_go_monitor
    vibe_cli --> vibe_monitor
```

[Linux CLI Setup](https://github.com/mikaeltorni/linux_codex_claude_code_setup)
provides the agent commands. The [token counter](https://github.com/mikaeltorni/linux_codex_token_counter_dep)
is a setup dependency. See [workstation.json](../workstation.json) for the
exact project and component IDs behind both diagrams.
