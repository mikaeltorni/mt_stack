# MT Stack — Ubuntu GNOME Workstation Installer

[![Last commit](https://img.shields.io/github/last-commit/mikaeltorni/mt_stack)](https://github.com/mikaeltorni/mt_stack/commits/master)
[![Commit activity](https://img.shields.io/github/commit-activity/m/mikaeltorni/mt_stack)](https://github.com/mikaeltorni/mt_stack/graphs/commit-activity)
[![Issues](https://img.shields.io/github/issues/mikaeltorni/mt_stack)](https://github.com/mikaeltorni/mt_stack/issues)

MT Stack is an Ubuntu GNOME workstation installer that lets users select desktop tools and coding-agent setup from separate Git repositories.

Use it to set up a full Ubuntu desktop in one go, or to add a single tool such as
window tiling, a system monitor or Claude Code. Every tool lives in its own public
repository, and MT Stack runs the selected installers and their prerequisites.

[Quickstart](#ubuntu-gnome-workstation-quickstart) · [Requirements](#requirements) · [Projects](#linked-public-projects) · [Environment variables](#environment-variables) · [FAQ](#mt-stack-faq) · [MIT license](LICENSE.md)

## Ubuntu GNOME workstation quickstart

With Git and Python 3.11 or newer, preview a GNOME extension that outlines the focused window. Only the first command downloads anything.

```bash
git clone https://github.com/mikaeltorni/mt_stack.git ~/projects/mt_stack
cd ~/projects/mt_stack
bash install.sh --list
bash install.sh --select linux_window_selection_indicator --dry-run
```

Look for the indicator installer followed by `--default`. The preview leaves
your desktop unchanged. To install it, repeat the last command without
`--dry-run`. After login, switch between windows and check that the outline
follows focus.

### Browse the workstation menu

The menu can download all available projects, including the large Codex
checkout, to read their component lists before you choose. Cancelling leaves
those folders in place. Use `--select` to limit downloads.

```bash
bash install.sh --workstation --fetch --menu
```

Move with the arrow keys, press Space to select a project, Right to choose its
components, and Enter to install. Press `q` or Escape to cancel.
Configurable components can show their current setting in brackets. Press Right
to edit one. When a component needs a setting before installation, selecting it
with Space opens the prompt. Cancelling that prompt clears the selection.
These prompts use the same project paths and privileges as installation. With
`--dry-run`, the menu shows the command without opening the prompt.

`--workstation` selects the full desktop profile, and `--fetch` lets it download
projects you do not have yet. They are cloned next to MT Stack, in `~/projects`.

![MT Stack previews the installer command for the focused-window outline in its separate owner checkout](docs/workstation-selection.svg)

## What you get

- **One menu** for desktop tools, hotkeys, coding-agent CLIs and base packages.
- **A preview first:** `--dry-run` prints the commands without installing anything.
- **Your checkouts stay yours:** the hub never pulls, resets or merges a repository you already have.
- **Missing prerequisites are added for you,** and only when they are needed.
  The hub checks command versions before reusing Node.js, npm, tmux or Kitty.
  It checks each coding CLI’s version format and looks in its standard install locations.
- **No lock-in:** each project also installs on its own, without MT Stack.

## Requirements

- Ubuntu with GNOME. Tested on Ubuntu 24.04.5 LTS (x86_64) with GNOME Shell 46 on X11.
- Git, and Python 3.11 or newer.
- A user account with sudo access. Run the installer as yourself, not with `sudo`.
- Internet access. No GitHub login is needed.

Some projects need more, such as Node.js or Rust. Each project's README lists its own
requirements. The hub and 13 default owners used 21.8 MiB for fresh source
checkouts in a local measurement. Packages and build files need extra space.
See [download sizes and build time](docs/verification.md#download-sizes-and-build-time)
before planning an installation.

## Install the workstation profile

The workstation defaults select components from 13 projects plus any missing
prerequisites. Review the preview before running the second command.
Avoid `--all` for routine setup. It includes optional tools such as LUKS
encrypted storage management.

```bash
bash install.sh --workstation --fetch --default --dry-run
bash install.sh --workstation --fetch --default
bash install.sh --workstation --detect
```

This changes your desktop: for example, it installs a bottom Dash-to-Panel taskbar and
disables Ubuntu Dock. The [workstation profile reference](docs/workstation-profile.md)
explains the choices, and [`workstation.json`](workstation.json) lists every default
component. New GNOME extensions may need a new login session before they appear.

### Install only one tool

```bash
bash install.sh --select linux_taskbar_monitor --dry-run
bash install.sh --select linux_taskbar_monitor
```

Both profiles reuse Agent Command Center for Keyboard Workflows when its installed worktree cache supports the calls Keyboard Workflows uses. If the cache is missing or incompatible, the hub runs the Agent Command Center installer first.

### Which profile should I use?

| Profile | Command | Default selection |
| --- | --- | --- |
| Linked projects | `bash install.sh` | Three coding-agent skills: SSH VM, GitHub SEO and GitHub Portfolio Scan |
| Workstation | `bash install.sh --workstation --fetch` | The full Ubuntu GNOME desktop |

Without a terminal, running `install.sh` with no action installs the profile's defaults
instead of opening the menu.

## Common commands

Spell out each option and choose at most one action. To select several projects,
use one `--select OWNER1,OWNER2` and repeat `--components OWNER=IDs` for each owner.

| Command | What it does |
| --- | --- |
| `bash install.sh --list` | List the available projects |
| `bash install.sh --list-components PROJECT` | List the parts of one project |
| `bash install.sh --select PROJECT --components ID` | Install one part of a project |
| `bash install.sh --detect` | Show what is installed. An incomplete reply stops the scan and identifies the missing components. Add `--dry-run` to skip missing checkouts and report their count |
| `bash install.sh --reconfigure PROJECT` | Apply installed parts again |
| `bash install.sh --uninstall PROJECT` | Remove a project's installed parts |
| `bash install.sh --verbose --check` | Show owner names, paths and registry counts on stderr and request detailed owner output |
| `bash install.sh --help` | Show all options |

Add `--workstation` to use the desktop profile and `--dry-run` to preview an
installation or removal. Missing catalogs leave IDs unverified. Fetch the catalog with
`bash install.sh --list-components PROJECT` before relying on a preview. With
`--workstation`, the catalog marks the profile-selected components as defaults.

Some system changes cannot be undone automatically; check the
project's README before uninstalling. See the
[command reference](docs/command-reference.md) for every option.

## Update MT Stack and its projects

MT Stack never pulls the projects for you. Update the hub and each project folder, then install again:

```bash
cd ~/projects/mt_stack
git pull --ff-only
git -C ~/projects/linux_taskbar_monitor pull --ff-only
bash install.sh --reconfigure linux_taskbar_monitor
```

Repeat the last two commands for each project you use. `--reconfigure` applies the parts that are already installed. To narrow the selection, pass `--components` with at least one installed component ID. The hub checks the entire request before installing prerequisites. The Codex fork also accepts an explicit `codex_cli` request to reclaim a replaced installation. For a project from the desktop profile, add `--workstation`. If `git pull` reports local changes, save or commit them first.

Updated GNOME extensions may need a new login before the new version loads.

## Remove projects

Preview the removal, then run it without `--dry-run`:

```bash
bash install.sh --detect
bash install.sh --uninstall linux_taskbar_monitor --dry-run
bash install.sh --uninstall linux_taskbar_monitor
```

Name several projects with commas, and add `--workstation` for projects from the desktop profile. Add `--components ID` to remove only one part of a project.

Before uninstalling, check the [removal guide](docs/removal-matrix.md) and back up any settings or keys the selected components delete. The menu blocks removal of direct and indirect prerequisites of selected installs, even when an intermediate tool is already installed. When you remove several projects together, the hub removes dependents before their prerequisites. To remove the whole stack, uninstall each project shown as installed. Leave `linux_installations_setup` until last because other projects use its packages.

Uninstall leaves the Git checkouts in place. Look in the folder you used with `--projects-dir` or `MT_STACK_PROJECTS_DIR` (default `~/projects`). Keep any existing checkouts the hub reused. If you also want to remove source files, delete only individual clones created for this setup, including the hub itself if appropriate. Check each for local changes, unpushed commits and linked worktrees first. Leave the projects folder itself in place.

## Environment variables

You do not need to set any of these for a normal installation. The path variables are
for checkouts kept somewhere other than the default projects folder.

| Variable | Default | What it does |
| --- | --- | --- |
| `MT_STACK_PROJECTS_DIR` | `~/projects` | Folder that holds the project checkouts. `--projects-dir PATH` overrides it. |
| `PROGRAMMING_PROMPTS_DIR` | `programming_prompts` in the projects folder | Prompts and skills source for Linux CLI Setup and Agent Command Center. |
| `PGS_OFFLINE` | `0` | Set to `1` to require a local `programming_prompts/skills` directory for Cursor skills. The hub sets this for `--offline` and for `--workstation` without `--fetch`. |
| `PGS_PROJECTS_DIR` | `MT_STACK_PROJECTS_DIR` | Projects folder used by Linux Programming Setup's Cursor skills. `PROJECTS_DIR` remains a compatibility alias. |
| `PGS_PROGRAMMING_PROMPTS_DIR` | `programming_prompts` in the projects folder | Cursor skills source used by Linux Programming Setup. `PROGRAMMING_PROMPTS_DIR` is also accepted as a compatibility alias. |
| `PGS_CURSOR_SKILLS_REPOS` | All owners in the selected profile | Repositories that receive Cursor skills. `CURSOR_SKILLS_REPOS` remains a compatibility alias. |
| `CODEX_TOKEN_COUNTER_DIR` | `linux_codex_token_counter_dep` in the projects folder | Token counter used by Agent Command Center. |
| `CODEX_CLAUDE_SETUP_DIR` | `linux_codex_claude_code_setup` in the projects folder | Linux CLI Setup checkout used by Agent Command Center. |
| `WINDOW_SELECTION_INDICATOR_DIR` | `linux_window_selection_indicator` in the projects folder | Window outline checkout used by Agent Command Center. |
| `ACC_PURGE_NVIDIA_DATA` | `0` | Set to `1` to request deletion of the target user’s default NVIDIA data directories when removing Agent Command Center’s `nvidia_notify_hook`. Use `--dry-run` to check eligibility and back up sessions and settings first. |
| `ACC_DIR` | Agent Command Center checkout | Keyboard Workflows uses this path first, then `AGENT_COMMAND_CENTER_DIR`, then the selected projects folder. |
| `AGENT_COMMAND_CENTER_DIR` | `linux_agent_command_center` in the projects folder | Agent Command Center checkout used by Keyboard Workflows. |
| `TTS_CLI_SETUP_DIR` | `linux_codex_claude_code_setup` in the projects folder | Linux CLI Setup checkout used by the speech announcements. |
| `TTS_CLI_SETUP_OFFLINE` | `0` | Set to `1` to stop the speech installer fetching Linux CLI Setup. `--offline` sets it for you. |
| `CFG_LIS_INSTALL_SH` | `linux_installations_setup/install.sh` in the projects folder | Installer that supplies favorite metadata to Linux Configuration Setup. `LIS_INSTALL_SH` remains a compatibility alias. |

These apply to every project installer that MT Stack starts. Installers that run with `sudo` may not receive them.

| Variable | Default | What it does |
| --- | --- | --- |
| `ISC_LOG_LEVEL` | `debug` | Least important messages to log: `verbose`, `debug`, `info`, `warn` or `error` |
| `ISC_LOG_DIR` | `.log` in each project folder | One folder for all installer logs |
| `INSTALLER_UPDATE_REPOS` | `0` | `1` lets a project installer run `git pull` in other projects it uses |

For example, `ISC_LOG_LEVEL=info bash install.sh --select linux_taskbar_monitor`. MT Stack always turns off automatic reboots in the installers it starts.

Each tool has its own settings too. The [project settings list](docs/project-settings.md) links to every one.

## Linked public projects

Choose projects by name. The token counter is a dependency of Agent Command Center and is hidden from normal selection.
You can also browse the [repositories tagged `mt-stack` on GitHub](https://github.com/search?q=user%3Amikaeltorni+topic%3Amt-stack+is%3Apublic+fork%3Atrue&type=repositories).

### Desktop, windows and hotkeys

| Repository | What it does |
| --- | --- |
| [`linux_automatic_window_tiling`](https://github.com/mikaeltorni/linux_automatic_window_tiling) | GNOME extension that automatically tiles windows of the same application. |
| [`linux_taskbar_window_count`](https://github.com/mikaeltorni/linux_taskbar_window_count) | GNOME extension adding per-application window-count badges to taskbar icons. |
| [`linux_taskbar_monitor`](https://github.com/mikaeltorni/linux_taskbar_monitor) | GNOME Resource Monitor with live CPU, memory, disk and GPU metrics in the panel. |
| [`linux_window_selection_indicator`](https://github.com/mikaeltorni/linux_window_selection_indicator) | GNOME extension drawing a visible outline around the focused window. |
| [`linux_active_monitor_placement`](https://github.com/mikaeltorni/linux_active_monitor_placement) | Places new windows on the monitor you are currently using. |
| [`linux_monitor_window_hotkeys`](https://github.com/mikaeltorni/linux_monitor_window_hotkeys) | GNOME extension for monitor movement, half-tiling and workspace send-mode hotkeys. |
| [`linux_hotkey_setup`](https://github.com/mikaeltorni/linux_hotkey_setup) | Desktop, workspace and window-placement keyboard shortcuts. |
| [`linux_hotkey_window_tools`](https://github.com/mikaeltorni/linux_hotkey_window_tools) | Pointer-driven window move/resize hotkeys and a Kitty open-and-sort hotkey. |
| [`linux_workspaces_setup`](https://github.com/mikaeltorni/linux_workspaces_setup) | Workspace popup indicator and monitor hotkey integration. |
| [`linux_task_workspaces`](https://github.com/mikaeltorni/linux_task_workspaces) | Named task workspaces with saved layouts; bootstraps Rust for the native monitor, hotkey and workspace helpers. |

### Coding agents

| Repository | What it does |
| --- | --- |
| [`linux_codex_claude_code_setup`](https://github.com/mikaeltorni/linux_codex_claude_code_setup) | Installs the coding-agent CLIs (Codex, Claude Code, Cline, Grok, Qwen, OpenRouter, OpenCode, Vibe) and the Programming Prompts skills; the linked profile's default owner. |
| [`codex`](https://github.com/mikaeltorni/codex) | Public Codex fork: native CLI and Code Mode host build with fork-specific usage-limit features. |
| [`programming_prompts`](https://github.com/mikaeltorni/programming_prompts) | Programming Prompts policies, plugins and skills; the source deployed for coding-agent CLIs and Cursor. |
| [`linux_agent_command_center`](https://github.com/mikaeltorni/linux_agent_command_center) | Optional coding-agent command center: session tracker, monitoring and launch wrappers. |
| [`linux_keyboard_workflows`](https://github.com/mikaeltorni/linux_keyboard_workflows) | Optional hotkey automation and agent-linked notes; requires a verified Agent Command Center installation. |
| [`linux_taskbar_agentic_coding_cli_status_bar`](https://github.com/mikaeltorni/linux_taskbar_agentic_coding_cli_status_bar) | GNOME panel indicator for coding-agent usage and rate limits, with a tmux debug console. |
| [`linux_coding_agents_status_bar`](https://github.com/mikaeltorni/linux_coding_agents_status_bar) | Terminal status lines showing coding-agent CLI usage and limits. |
| [`linux_codex_claude_code_tts_announcements`](https://github.com/mikaeltorni/linux_codex_claude_code_tts_announcements) | Standalone speech engine and spoken notifications for coding-agent events. |
| [`linux_codex_token_counter_dep`](https://github.com/mikaeltorni/linux_codex_token_counter_dep) | Codex token counter that Agent Command Center needs; the hub installs it when missing, non-executable or lacking the required APIs. |
| [`linux_lmstudio_local_agents`](https://github.com/mikaeltorni/linux_lmstudio_local_agents) | LM Studio app, local model serving and model selection. |
| [`linux_kitty_terminal_description`](https://github.com/mikaeltorni/linux_kitty_terminal_description) | Kitty tab/window title summaries and conventional commit-subject generation. |

### Base system and configuration

| Repository | What it does |
| --- | --- |
| [`linux_installations_setup`](https://github.com/mikaeltorni/linux_installations_setup) | Base Ubuntu packages (tmux, Kitty, Node.js, build tools, GNOME tooling) that other owners' components require. |
| [`linux_configuration_setup`](https://github.com/mikaeltorni/linux_configuration_setup) | GNOME, Kitty and tmux settings plus taskbar favorites, including Dash-to-Panel. |
| [`linux_programming_setup`](https://github.com/mikaeltorni/linux_programming_setup) | Cursor editor, extensions and programming skills. |
| [`linux_luks_configuration`](https://github.com/mikaeltorni/linux_luks_configuration) | Opt-in LUKS tools and explicitly selected encrypted-volume provisioning. |
| [`linux_installation_scripts_functions`](https://github.com/mikaeltorni/linux_installation_scripts_functions) | Shared installer framework: the component menus, runtime and helpers every owner's `install.sh` builds on. |

## Related Linux setup projects

- [Repository SEO Optimization](https://github.com/mikaeltorni/repo_seo_optimization) keeps the
  scorecards used to review these repositories. It is recorded as a metadata-only
  maintenance link and has no installer or selectable components.
- [Linux Discord Rich Presence](https://github.com/mikaeltorni/linux_discord_rich_presence) shows
  coding-agent activity in Discord. Install it from its own repository.
- [Git folder counts](https://github.com/mikaeltorni/linux_git_folder_counts) shows Git commit counts
  in GNOME folder lists. Install it from its own repository.

## MT Stack FAQ

### Which Ubuntu desktop was tested?

The [November profile](docs/verification.md#historical-ubuntu-checks) was installed twice on Ubuntu 24.04.5 with
GNOME Shell 46 on X11. Two desktop settings have since joined the defaults. For other Ubuntu releases, GNOME versions and Wayland,
check the support notes in each owner's repository.

### How do I preview the default workstation install?

Run `bash install.sh --workstation --fetch --default --dry-run` from the hub
checkout. It prints the clone and installer commands and leaves the planned
installation unapplied.

### Does the default workstation profile need a GitHub login?

All owner repositories and the Programming Prompts source are public.
Individual coding providers may still require their own login.

### Why did the menu stop during configuration discovery?

MT Stack skips optional configuration queries when an older installer explicitly reports the requested option as unsupported. Other query failures stop the menu and identify the affected owner.

### Why did an owner query time out?

MT Stack can check four owners at once and waits up to 30 seconds for each metadata command. The entire metadata scan has a 60-second limit. Cancelling the scan also stops running queries. Run the reported command in that owner’s checkout to diagnose the delay.

### Does MT Stack update repositories I already cloned?

MT Stack checks the origin of each existing checkout and uses its current
files. Update an owner's checkout separately when you want a newer version.

The menu and aggregate queries validate up to four existing checkouts at once.
Each local Git check has a 30-second timeout. Missing repositories are cloned
one at a time in profile order when fetching is enabled. Each clone has a
120-second limit. If a clone times out, MT Stack reports the owner, stops Git
and its helpers, and removes the partial checkout so you can retry.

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

### Why does the installer say a checkout is missing?

The workstation profile downloads projects only when you add `--fetch`. Add it, or
clone the project into your projects folder yourself.

## More documentation

- [Installer architecture](docs/how-it-works.md#installer-architecture)
- [Component dependencies](docs/workstation-profile.md#component-dependencies)

- [Workstation profile reference](docs/workstation-profile.md): defaults, Agent Command Center, Antigravity and LUKS
- [Command reference](docs/command-reference.md): all options and prerequisite handling
- [Platform support](docs/platform-support.md): tested and declared platforms for 25 selectable owners
- [Removal and reversibility](docs/removal-matrix.md): what each owner removes and what it leaves behind
- [How MT Stack works](docs/how-it-works.md): the hub, project ownership and the Codex fork
- [Verification and maintenance](docs/verification.md): isolated checks, disposable VM instructions and recorded results
- [Migration record](MIGRATION.md): repository history and audits

MT Stack uses the [MIT license](LICENSE.md) and includes a [disclaimer](DISCLAIMER.md).
Each linked repository keeps its own license.
