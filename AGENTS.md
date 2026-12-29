# Public Linux setup hub

`mt_stack` links independent public Linux setup repositories gradually migrated
from `installation_scripts`. Keep the old setup chain working.

When asked to transfer another project:

- Confirm its actual public GitHub visibility, Linux setup purpose, immutable ID and default branch. Add a link in `repositories.json`; keep private candidates out of the active registry.
- At the top of each newly linked project’s root `README.md`, immediately after its title, add the same membership description used by the other owners: `This repository is part of [Mt_stack](https://github.com/mikaeltorni/mt_stack), a collection of independent Linux setup projects.` Verify the link and preserve the project’s own introduction.
- Keep each project in its own external Git checkout. Never embed its source, a repository snapshot or a Git submodule in this hub.
- Fix installer behavior in the owning repository. Every linked project needs a standalone `install.sh`, selection menu and clean-install support without required private downloads or private sibling repositories.
- Preserve owner licenses and user configuration. Keep user-mode installation sudo-free and follow the selected Linux desktop deployment policy.
- Test external checkout discovery, clone/reuse, selection, failure behavior and the owner independently. Update README and MIGRATION; distinguish local fixes from published source.
- Preserve the hub's MIT license and disclaimer. Never push, publish or change visibility unless explicitly requested.

The public hub starts from a reviewed source snapshot. Keep the separate
legacy private history out of this repository, including through merges or
copied Git refs. See `MIGRATION.md` for the release record.

## Parallel work across linked repositories

When the user asks to edit several linked repositories, or all repositories in the
stack, use subagents to finish faster. This is a standing request, so do not ask
again.

- Take the repository list from `repositories.json` when the request covers the
  whole stack.
- Start one subagent for every repository in the request, all at once, with no limit
  on their number. Each works in its own worktree under that repository's
  `.worktrees/` store and commits there.
- Skip a repository only for a stated reason, and report it.
- To protect the machine, limit build jobs and check free disk space. Do not reduce
  the number of subagents.
- If repositories depend on each other's change, finish and deliver the shared part
  first, then run the rest in parallel.
- The parent reviews each branch, merges it into that repository's live branch and
  runs any installer or reload once per repository.
- Keep the hub itself limited to registration and routing.

## New repository initialization

Initialize new repositories created from Mt_stack with `git init --initial-branch=master`. Set their GitHub default branch to `master` when publishing.

Before implementing a new stack owner, add a root `LICENSE.md` with the full
MIT text and the appropriate copyright year and holder. Add a root
`DISCLAIMER.md` matching the hub's disclaimer. Use this hub's legal files as
the templates and include both in the new owner's initial commit.

## Component dependencies

Document every cross-repository prerequisite in the dependent owner's root
README immediately below its Mt_stack attribution. Name the affected
components and link the owner that provides each prerequisite. Explain the
behavior on a clean installation and with an existing base installation.

The installer must detect the actual prerequisite before acting. Reuse an
installed base and run the requested dependent normally. If it is missing,
run only the required base components through the owning installer, verify
the result, and then apply the dependent. Stop dependent actions if a required
base fails. Preserve explicit base selections, keep discovery and uninstall
free of auto-installs, and keep offline checkout rules. Use the same
dependency path for CLI, aggregate menu, and single-owner configuration actions.

Use the profile's component dependency map for hub-managed prerequisites.
Keep provider-specific installation and optional integrations with their
owners. Test clean and repeated installs through the public entrypoints.

## Installer performance

Apply these rules to the hub and every linked repository. Keep build and
installation decisions in the repository that owns the component.

- On a targeted update, verify prerequisites with the owner's detection
  command before reusing them. Missing, stale or uncertain results require
  setup and verification. Honor explicit reinstall and update requests.
  Avoid rerunning unrelated provider, plugin or package installers.
- Build compatible Rust targets together in one locked Cargo invocation per
  workspace and profile. Let Cargo schedule jobs and reuse its build cache.
  Show build progress and lock waits on stderr. Keep machine-readable stdout
  clean. Measure link-time optimization costs before changing release settings.
- Verify clean and repeat installs in isolation. For concurrent installs, check
  shared build directories and final artifacts. Exercise failed builds and
  detection failures so stale outputs cannot pass as successful updates.

## Installer framework contract

Every new or updated owner must support the shared installer framework maintained
by `linux_installation_scripts_functions`. Keep menu behavior in that owner;
use its maintained implementation or a generated, licensed support package with
provenance and a verifiable source manifest. A clean checkout must resolve the
framework without a required private download, private sibling or prefilled cache.
Preserve explicit framework overrides for development and the old setup chain.

The standalone menu and programmatic commands must call the same operations:
`bash install.sh --list-components`, `--select ID,...`, `--default`, `--all`,
`--detect`, `--reconfigure ID,...`, `--uninstall ID,...`, and `--export-selection`.
An atomic project may expose one real component. Discovery/help/export must be
side-effect free; reject malformed input and unknown IDs before any install or
uninstall effects. Preserve documented core-only empty selections.

Verify both interfaces: exercise multi-selection, nested configuration where
present, installed-state detection, removal, cancellation and rejection through
real terminal tests and isolated CLI fixtures. The aggregate hub must retain the
same selected component IDs and action semantics as direct owner commands.
Document receipt-only removal when an owner deliberately cannot reverse an action.

Generated MIT installer support is an allowed shared library subset, not a copy
of an application repository. Retain its license and provenance; maintain and
regenerate it from the framework owner rather than editing consumer copies.
Never embed application source, private repository snapshots or submodules in
this hub. Test a fresh isolated checkout without credentials or a live desktop
before admitting an owner, and retain the existing setup-chain compatibility tests.

## Coding-agent installer security

Preserve the December 7–8 installer hardening in
`linux_codex_claude_code_setup` when adding or updating harnesses.

- Pin reviewed vendor versions in the owning installer. The changes pinned
  uv 0.13.10, Mistral Vibe 3.1.5, Cline 3.0.76, OpenCode 2.4.3,
  rustup-init 1.29.3, Claude Code 2.1.333, Grok 1.0.104 and the optional
  npm Codex 0.172.0. Preserve version pinning when refreshing these releases
  (`1ef4299`, `8880624`, `e003f11`, `2219ead`, `a07d90f`).
- Download executable assets to disk and verify their pinned SHA-256 before
  execution or extraction. Claude and Grok installer scripts are verified
  before Bash runs them. Reject missing or mismatched digests. Preserve the
  immutable installer-framework revision and manifest verification before
  sourcing framework downloads (`c0fd648`, `1802bf6`, `92bc4da`).
- Preserve the repository URL allowlist and recorded commit verification for
  installer-managed clones. Reuse existing checkouts without an implicit pull.
  Where the owner supports explicit updates, validate the origin and record
  the before and after commits (`7f0056d`).
- Keep registry-driven Claude and Cline updates pinned by default. Allow newer
  versions only with `AGENT_AUTOUPDATE_ALLOW_NEWER=1` and reject an update age
  floor below 24 hours. Keep the Codex hook-trust bypass opt-in
  (`f816363`, `dec0dea`).

The hub default branch is `master`. Linked owners keep their own default branches.
The hub owns only repository registration, cloning/reuse and installer routing.
Existing checkouts are reused without pull, checkout, reset or merge. Public
owner updates remain local until the user requests publication.

After implementation and documentation changes are complete, maintain SEO
through the maintainer's separate `repo_seo_optimization` repository. Read its
`AGENTS.md`, follow its workflow, and retain SEO evidence there.

## GNOME verification on a live Ubuntu VM

A booted Ubuntu live ISO can run the workstation desktop checks without an OS
installation. Keep the guest on the same boot for repeat installs and attach
a writable scratch disk for build caches and large downloads. Run the normal
workstation installer and check detected components separately from desktop
behavior. When testing the base-system installer directly, set
`INSTALLER_NO_REBOOT=1` in the installer process, including when running under
sudo. For example, use
`sudo env INSTALLER_NO_REBOOT=1 bash install.sh --select nodejs` from the
`linux_installations_setup` checkout.

For GNOME 46 on X11, prepare the supported Shell reload extension before the
test Shell starts so it can discover the extension. Verify its restart D-Bus
method before using the installed audible reload helper. Confirm the Shell
bus owner changed and wait for the target extensions to become active. If the
current Shell cannot see the reload extension, use a nested Xephyr X11 GNOME
session with isolated D-Bus and configuration on the same live guest. Apply
the workstation settings there and verify active extensions, panel placement
and window geometry using a normal GTK window and the actual display size.

Exercise Ctrl+Back with an accessible Back-button mouse in the session that
runs both the input service and the tiling extension. Record direct window
action checks separately from the end-to-end gesture result.
