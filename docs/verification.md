# MT Stack Verification and Maintenance

Test commands, disposable-VM checks and recorded results for maintainers.

[Back to the MT Stack README](../README.md)

## Verification and maintenance

The current workstation profile selects **57 defaults across 13 owners**.
The suite checks the provider of each prerequisite, both profiles’ dependency
maps, the diagrams and the pinned installer support files. It compares today’s
owner and component pairs with the [November defaults](../tests/workstation-defaults-f5a6758.json)
from hub revision `f5a6758`. This fixture also works in a shallow checkout.
It cannot establish that extensions are active on a running desktop.

Run `bash tests/check_vm_readbacks.sh` to verify the VM menu and notification
checks with simulated settings and menus. The fixture checks that a menu that
leaves a setting unchanged fails on both a first run and a repeat run.

### Check local owner interfaces

This check invokes the LUKS installer. Run it only in a disposable VM with
verified backups and an explicitly attached test disk. Put trusted checkouts
of every installer and the token counter in one directory, then
run the following command separately from the fixture suite.

```bash
MT_STACK_VM_TEST=1 MT_STACK_PROJECTS_DIR="$HOME/projects" python3 tests/check_owner_contracts.py
```

The check runs each owner’s component listing in a temporary home and compares
it with offline hub discovery. It validates prerequisite IDs and both profiles’
selection exports. An empty workstation default list leaves the owner disabled. If you enable
it, the menu starts with the owner’s own component defaults. The token counter
provides a prerequisite only. The SEO repository has no installer components.
Missing installer checkouts fail the check. It never requests an install or fetch.

## Download sizes and build time

On December 29, 2026, the hub at `34c7b75` and the 13 owners selected by its
workstation defaults produced **6.2 MiB of compressed Git data** and occupied
**21.8 MiB on disk** including Git history. These figures cover source code only.
The measurement used four concurrent local clones with
`git clone --no-local --single-branch --no-tags`, summed the Git pack sizes
and measured each fresh checkout with `du -sB1`. The clones took 1.7 seconds
on local storage. GitHub transfer time and pack sizes will vary.

Allow extra space and bandwidth for missing prerequisites, system packages,
applications, caches and build outputs. Existing checkouts are reused.
The optional Codex release build took 34 minutes in the historical VM run
below. The VM had a 48 GiB scratch disk. Its capacity was a test condition,
not a measured minimum. Total download size, peak storage and elapsed time
for a clean 57-default installation remain unmeasured.

## Historical Ubuntu checks

The November run covered 55 defaults. Compared with `f5a6758`, the current
profile adds `hide_notification_banners` and `new_window_focus`. To verify
the new profile, repeat the install on a disposable guest and run
`MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh workstation-installed` after each pass.
Record the hub and owner revisions. The standalone
`MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh workstation-focus-notifications`
phase checks strict window focus, general banners enabled and the active
screenshot suppression extension. It also runs during `workstation-installed`.

Verify visible behavior separately on the guest. With a text editor focused,
launch Kitty from a delayed command and confirm typing still reaches the editor.
Take a GNOME screenshot and confirm no screenshot banner appears. Then run
`notify-send "VM banner control"` and confirm the ordinary banner appears.
Record each result separately from component detection and settings checks.

The recorded Ubuntu 24.04.5 GNOME 46 X11 run used `ssh -T` for remote commands.
The [Ubuntu rerun record](../MIGRATION.md#no-tty-ubuntu-rerun-on-2026-11-26)
lists the workstation, optional owner, and live desktop checks.

```bash
bash tests/run_tests.sh
```

The hub suite uses real Git fixture clones and external checkouts to verify
clone/reuse, offline rejection, path/origin checks, dry runs, terminal menus,
component routing, rejection preserving state, and the `master` branch contract.

### October 2026 subset

The five local owners in that run were also queried through the hub in offline mode.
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
the owners' documented prerequisites and checking out the prepared owner commits.
Run the menu check with stock owner configuration and the `dconf` command
available in the guest. The check sets and verifies a distinct starting value
for each setting before applying its menu selection. It then verifies Kitty's
1300-pixel width, the bottom-right badge and the 0.5-second monitor update
interval. It restores each original setting after the attempt, including keys
that were unset.

```bash
bash tests/check_vm_limits.sh
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh discovery
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-desktop
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-codex
MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-five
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

`discovery` runs hub tests, opens and cancels the real menu for every registered
installer owner, and checks component discovery/export and invalid-selection
rejection for every owner with selectable installer components. Dependency-only
registry entries are excluded from menu checks. `install-desktop` and
`install-codex` install twice;
`install-five` (historical alias `install-all`) runs only coding-agent setup, Codex, tiling, window counts and
Resource Monitor once. For a default workstation installation,
preview `bash install.sh --workstation --offline --default --dry-run` with all
registered checkouts present, then use
`MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-workstation` once
the disposable targets and required inputs are ready to install the profile's
default selections. Preview the bulk installation separately with
`bash install.sh --workstation --offline --all --dry-run`. Use
`MT_STACK_VM_TEST=1 bash tests/check_vm_stack.sh install-workstation-all`
only when explicitly installing every component in every workstation owner.
This includes the opt-in [encrypted volume](workstation-profile.md#luks-encrypted-volumes). `installed` checks default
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

## Final local audit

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

Follow [AGENTS.md](../AGENTS.md) when adding an owner. The [migration audit](../MIGRATION.md)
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
[VM verification record](../MIGRATION.md#ubuntu-vm-verification-on-2026-11-26)
for the tested workstation, skill, and encrypted-volume paths.

[Repository SEO Optimization](https://github.com/mikaeltorni/repo_seo_optimization) is a Mt_stack maintenance repository. Its scorecards and publication evidence are in scope for stack review. It is registered as metadata-only because it has no installer, and has no selectable installer components.
