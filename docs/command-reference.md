# MT Stack Command Reference

Every `install.sh` option, how checkouts and prerequisites are handled, and what the exit codes mean.

[Back to the MT Stack README](../README.md)

## Menu and checkouts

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

Without `--fetch`, workstation actions use only existing owner checkouts.
With `--fetch`, the hub may clone missing workstation owners for component
discovery or installation; cancelling a menu leaves any new checkout in place.
`--dry-run` prints clone previews but does not create checkouts or run installers.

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
requires existing checkouts. For Cursor skills, prepare the `skills` directory under
`PGS_PROGRAMMING_PROMPTS_DIR` before applying. `--dry-run` previews clone and installation actions.
The hub can still query component catalogs and installed state from existing
owners. `--help` / `-h` lists flags.

## Select components centrally or use an owner directly

```bash
bash install.sh --offline --workstation --list-components linux_window_selection_indicator
bash install.sh --offline --workstation --select linux_window_selection_indicator --components outline --dry-run
bash install.sh --offline --configure linux_taskbar_monitor
```

The hub's complete interface is:

The public repository registry also contains `repo_seo_optimization` as a
metadata-only maintenance link. It has no `install.sh`, is not listed as an
installable owner, and is never fetched by installer commands.

| Form | Behavior |
| --- | --- |
| `bash install.sh`, `--menu` | Shared repository/component selection; no arguments use defaults without a terminal. |
| `--help`, `-h` | Print usage. |
| `--verbose` | Include hub tracing on stderr. Owners receive `MT_STACK_VERBOSE=1` with this flag and `0` otherwise. Owners that support this setting can show extra diagnostics. May include local paths and complete plans. Review before sharing. Owner prompts, warnings and build progress remain visible by default. |
| `--list`, `--check` | List registry entries or validate the public Linux registry. |
| `--default`, `--all` | Install default repositories or every component of every owner. |
| `--select OWNER,...` | Install the named owners and required components. |
| `--components ID,...` | Select exact component IDs when the action targets one owner. |
| `--components OWNER=ID,...` | Repeat this option to assign exact component IDs to multiple selected owners. |
| `--list-components OWNER` | Query one owner's component catalog; with `--workstation`, show the profile's effective component defaults. |
| `--configure OWNER` | Open the owner's menu; requires a terminal. In nonterminal runs, use `--dry-run --configure OWNER` to preview or `--select OWNER,...` to install. Owners with declared cross-repository requirements use the hub's dependency-aware menu. |
| `--detect` | Print `OWNER<TAB>ID<TAB>installed` or `absent`. Each queried owner must report every catalog ID exactly once. Missing rows stop the operation before changes are applied. |
| `--export-selection` | Export registry defaults in the shared master JSON schema; does not apply them. |
| `--reconfigure OWNER,...` | Reapply installed components. Explicit IDs must be installed before setup starts, except for the Codex fork’s `codex_cli` recovery command. |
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
existing owners on stdout. Add `--verbose` to see individual clone commands on stderr.
The menu, detection and export can read up to four owners at once. Checkout preparation and installation run sequentially. Use `--verbose` to see each owner finish.
Each owner metadata command has a 30-second limit. A timeout stops the request and identifies the owner and command. Installation actions have no such deadline.
An explicit `--components OWNER=` preserves an empty selection, including
owner-defined core-only installation. Empty uninstall is a no-op. With no
installed components, maintenance performs no action. When an owner catalog is available, the hub rejects malformed,
duplicate, and unknown IDs before running any planned action. An unknown
component ID points to `--list-components OWNER`.

When you remove multiple projects, dependents run first, even when their
shared prerequisite is indirect. The menu rejects removing a prerequisite
needed by a selected installation before it applies any changes. For example,
installing the Cline status display protects Node.js even if Cline already
works. You can remove an optional Agent Command Center component while
installing Keyboard Workflows if the shared worktree module is compatible.
If that module needs a default installation, run the removal separately
after setup. Other removals run before installations.

A missing checkout makes the preview provisional. An exit code of zero with
an **unverified** warning means the hub could print the plan. It could not
check component names or defaults. Fetch one catalog with
`bash install.sh --list-components OWNER`, then repeat the preview.
Removal and reconfiguration without IDs need that catalog and installed
state. Partial query previews report how many unavailable owners were skipped.

**Sensitive component warnings.** Both profiles include LUKS `encrypted_volume` in
`--all`. Provisioning can erase the target device. The optional Keyboard Workflows
`key_logging` component records typed keys locally, including passwords. The hub
prints a warning before either component is installed or reconfigured; uninstall
does not show these provisioning warnings. Use `--default` for routine setup.
If installation stops, earlier changes may remain. Run `--detect` with the same
profile and check the failed owner's guide before retrying.

Removing Agent Command Center’s `nvidia_notify_hook` keeps `~/.codex-nvidia`
and `~/.local/codex-nvidia` by default. Back up these directories before setting
`ACC_PURGE_NVIDIA_DATA=1` for a removal command. Use the same setting with
`--dry-run` to see whether the purge is eligible and which default directories
it would affect for the target user. A custom `NVIDIA_CODEX_HOME` or
`NVIDIA_CODEX_NPM_PREFIX` outside those defaults, a symlink, or another
non-directory at a checked path blocks the purge. Agent Command Center checks
paths again during removal. If the checkout lacks support for preserving this
data, the hub blocks the entire removal batch. Update the Agent Command Center
checkout and preview again.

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

## Install a component with prerequisites

In both profiles, selecting `cline_cli` checks for Node.js 22 and npm. The hub asks Linux Installations Setup for `nodejs` only if needed. Keyboard Workflows accepts `ACC_DIR` first and the older `AGENT_COMMAND_CENTER_DIR` as a fallback.

The hub runs `tmux -V` and uses `--version` for Kitty, coding CLIs, Node.js and npm.
A failed command, unrecognized version or five-second timeout triggers setup.
The same checks must pass after setup before a dependent runs. Coding CLI
output must match the format of the selected CLI, including plain versions
for Cline and OpenCode.

The hub searches `~/.local/bin` and then `PATH`. If it finds no executable,
it also checks the CLI's standard managed directory:

| CLI | Managed directory |
| --- | --- |
| Codex | `~/.local/share/linux_codex_claude_code_setup/npm/bin` |
| Cline | `~/.local/share/linux_codex_claude_code_setup/cline-npm/bin` |
| Grok | `~/.grok/bin` |
| OpenCode | `~/.opencode/bin` |
| Vibe | `~/.local/share/uv/tools/mistral-vibe/bin` |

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
mode. To reuse that extension, the hub checks its identity and JavaScript file
and uses `gsettings` to confirm that its compiled settings schema is readable.

Linked TUI displays and local usage monitors check their matching
CLIs. The linked profile supplies Kitty for the title integration and tmux
for the taskbar debug console. It invokes only the required Ubuntu package
component. The workstation profile also supplies Kitty for terminal settings
and the open-and-sort hotkey.

## Requirements and behavior

**Historical VM evidence:** Ubuntu 24.04.5 LTS (x86_64) with GNOME Shell 46 on
X11 ran the November profile twice with 55 defaults. The current 57-default
profile still needs a clean installation and a repeat run on a disposable VM.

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

`--list`, `--check`, `--menu`, `--default`, `--all`, `--select`, `--list-components`,
`--configure`, `--detect`, `--export-selection`, `--reconfigure`, and `--uninstall`
are mutually exclusive modes. `--components ID,...` requires an installation
selection of one owner. For actions selecting multiple owners, use repeated
`--components OWNER=ID,...` assignments; every assignment must name a selected
owner. Combining `--components` with queries or `--configure` is rejected before
any owner runs.
All installation selections are validated before any owner installs. A child failure stops the run; earlier
successful owners are retained. Success and cancellation return 0; invalid
selections, checkout failures and child errors return 2.

`--check` checks the local registry and hub architecture. It does not query live
GitHub visibility or prove that unpublished owner commits are available remotely.
The registry's public status must be reverified when adding or updating links.
