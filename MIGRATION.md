# Linked repository migration audit

## Local verification on 2026-12-29

The local hub suite passed with isolated fixtures, including the loader pin,
profile dependencies, preview warnings and verbose output. Comparing the
owner and component pairs in `workstation.json` with `f5a6758` shows two
additions and no removals. The [verification guide](docs/verification.md)
separates this check from the older Ubuntu desktop results. These local
changes have not been published or tested in a new VM run.

## Public Codex token counter

[linux_codex_token_counter_dep](https://github.com/mikaeltorni/linux_codex_token_counter_dep)
is public on `master` at `5837d19` with GitHub ID `R_kgDOWToPfg`. The local
hub registers it as a dependency in both profiles. ACC requires the
`token_counter` component for Codex rollouts and project commit counts.
The VM fetched the public checkout and detected the installed executable.
The hub integration remains local until published.

## Legacy installer cutover on 2026-12-07

The linked registry and workstation profile each list all 24 owners in
the legacy installer's manifest at `d16a781`, using the current GitHub
names for Linux Agent Command Center and Linux Coding Agents Status Bar.
Both profiles also include Linux Active Monitor Placement. The former
Phrase Automation repository is superseded by Linux Keyboard Workflows.
The new owner is public, optional in both profiles, and installs after
Agent Command Center when its shared worktree API is missing.

The hub fixture suite passed for both catalogs, standalone and aggregate
selection, prerequisite ordering, action parity, rejection, and checkout
reuse. All 25 public owner default branches cloned without GitHub
credentials and returned standalone component catalogs. Both profiles
also passed dry-run plans for their defaults, all owners, Keyboard
Workflows, and Coding Agents Status Bar with those real checkouts.
These checks do not install packages or exercise a live GNOME session.

## Earlier private ACC and Phrase Automation workstation integration

The workstation profile supports Agent Command Center (ACC) on its own and
Phrase Automation with ACC. The public linked registry contains public owners.
Private sources remain in separate Git checkouts with their existing visibility.

The hub adds ACC before a Phrase Automation install when ACC's shared worktree
API is missing. It reuses an existing installation or honors an explicit ACC
component selection. A fresh ACC selection stages its required CLI setup,
focused-window indicator, and Programming Prompts checkouts before running the
ACC installer.

The hub suite exercises CLI and terminal-menu ordering, clean Git fixture fetch,
existing checkout reuse, and failure before downstream installation. An
isolated core install ran the real ACC owner installer without Phrase Automation
and exercised the installed help and session list. A second isolated install
ran both real owners, verified `pa help`, and checked the generated Phrase
Automation service unit. Native provider installation and desktop activation
were stubbed in that probe.

## Fresh workstation and favorites verification on 2026-11-27

The workstation profile omitted the `favorites` component and configured GNOME
before Cursor's launcher was installed. The owner also counted Ubuntu's stock
pins as installed. Hub commit `f5a6758` selects favorites after Cursor, and
Linux Configuration Setup commit `3d11593` applies the package owner's
default-on favorites and checks that the applied pins are still present.

A fresh Ubuntu 24.04.5 GNOME 46 X11 session started with stock Ubuntu pins and
no Cursor package. After the normal default install and the in-place X11
Shell reload, the hub exported and detected all 55 defaults across 13 owners.
The live checks confirmed the bottom panel on all eight workspaces, ten
active stack extensions, the workspace and virtual Back-button tiler
services, the configured terminal appearance, and five Cursor extensions.
All eight default favorites appeared on the panel, with seven other
pre-existing pins preserved. Clicking the Files favorite opened Nautilus.
Removing the Cursor pin caused the live audit to fail. The original pins
were restored and kept the same order on reconfigure.

The linked default run installed three skill components. All six files
installed into Codex and Claude matched the chosen Programming Prompts
source. Both profile catalogs matched the standalone owner installers for
all 34 entries. Full dry runs preserved the profile order, and all 210
invalid selections returned exit 2 before planning an installer action.
Remote commands used SSH with TTY allocation disabled.

## Bottom taskbar verification on 2026-11-26

The earlier workstation profile explicitly selected five Linux Configuration
Setup components and omitted that owner's default `dash_to_panel` component.
The VM had the stock GNOME top bar and Ubuntu Dock on the left. Hub commit
`861cff7` adds Dash-to-Panel to the workstation defaults.

On the Ubuntu 24.04.5 VM with GNOME 46 on X11, the hub installed pinned
Dash-to-Panel v73, disabled Ubuntu Dock, and detected all 54 defaults. After
the in-place X11 Shell reload, the 1024×768 display reserved the bottom
48 pixels on all eight workspaces. A four-window Terminal tiling check
showed a window-count badge of four alongside live Resource Monitor metrics.
The original favorites and the other enabled extensions were preserved.

Linux Configuration Setup commit `4894b9f` writes the monitor positions in
the format the extension expects and reports download failures through the
installer exit status. A targeted hub reconfigure cleared a deliberately
set top-panel override. The login reapply service ran successfully and
the panel remained active at the bottom. The saved `workstation-panel`
runner passed on the live VM and rejected a simulated top reservation.
All remote commands used SSH with TTY allocation disabled.

## No-TTY Ubuntu rerun on 2026-11-26

The fresh Ubuntu 24.04.5 live guest ran GNOME 46 on X11. The verified SSH
host key matched the console. Remote commands used `ssh -T`, and the guest
reported no `SSH_TTY` and no terminal on stdin, stdout, or stderr. Builds used
a separate test disk and the guest stayed on the same boot.

The exact hub revision `ad2eca9` passed its 12 checks and the documented
discovery runner. The catalog and action previews covered all 12 linked owners
and 22 workstation owners. The rerun checked 23 public repository and source
revisions against their anonymous GitHub heads. It also checked the authorized
Agent Command Center checkout. All 210 invalid selections returned exit 2
before planning any action.

The workstation profile installed from 13 fresh owner checkouts. All 53
defaults detected with the virtual Back-button mouse, including after the
resize fix and test cleanup. All nine workstation extensions, two selected
agent status extensions, and four Ubuntu extensions were active. Live X11
checks covered the two tiling modes, a workspace switch, send-mode, half
tiling, pointer movement and resize, the window outline, and the dock count.
The Kitty launcher opened on the active workspace through both its installed
helper and the documented `Super+Comma` override for the US keyboard layout.
The documented menu-apply runner applied one real setting in each of the three
desktop owners it covers. The linked profile installed the six expected skill
files, including the `ssh-vm` v0.0.19 instructions in Codex and Claude.

The owner repair `a5f12cf` in Linux Hotkey Window Tools fixes a resize jump
when the desktop leaves the pointer in place at the start of the gesture.
The saved X11 regression measured a 420×300 window shrinking to 160×83 while
the pointer was stationary. After the repair, the frame remained 420×300
until motion, changed in both directions about its center, and held its final
size when the shortcut was released. The owner installer deployed the exact
tested files through the hub.

The separate LUKS fixture passed target and consent guards, provisioning,
reopening, detection, and data preservation after receipt removal. The three
shared installer modules passed install, reconfigure, and removal. Agent
Command Center, the Kitty and TUI status components, the usage poller, and
Harbor passed their selected installation or runtime checks. LM Studio
returned 768 finite values for a local embedding. Kokoro generated 69,120
speech frames at 24 kHz. Playback produced 124,633 non-silent samples in an
isolated VM audio sink, and the original default sink was restored. The owner
suites passed for TTS (217), LM Studio (120), Kitty (49), and the taskbar
installer (106) after using the required packages and isolated test settings.
The desktop owner checks passed for automatic tiling (102 Python, 8 Rust),
window count (195 installer assertions, 35 JavaScript, 16 Rust), and Resource
Monitor (166 Rust, 44 Python, plus the shell lifecycle and framework checks).

The Codex fork at `b87b9262` built both native binaries in 54 minutes with one
Cargo job and 6 GiB of compressed swap. The `install-all`, `install-desktop`,
and `install-codex` verification phases passed and preserved the initial
binary hashes. The `installed` phase found both commands in a fresh login
shell, checked the ownership receipt, and confirmed Code Mode could open a
session, evaluate `6 * 7` to `42`, and close the session. `codex features list`
also confirmed that the reserve auto-switch opt-out was honored.

Runtime coverage used a single X11 display and a test account with no
configured provider credentials. Provider-authenticated calls, GPU-dependent
options, multi-monitor moves, and Wayland activation require their own
environments. Both profiles' full component selections passed command previews.

## Ubuntu VM verification on 2026-11-26

The Ubuntu 24.04.5 live guest ran GNOME 46 on X11. All 23 public repositories
in the original two profiles cloned without credentials. The 22 public
installer owners and the privately fetched Agent Command Center returned
catalogs matching their standalone installers. Programming Prompts was
verified as a content source.

The workstation profile installed across all 13 default owners. Nine MT Stack
extensions were active after the X11 Shell reload. The guest first detected
52 of 53 default components, and then detected all 53 after the window
placement service recognized a simulated mouse with a Back button. The boot
ID and cursor size matched the values recorded before installation.

| Local change | Verified VM result |
| --- | --- |
| `436405c` | Cold `--detect` and `--export-selection` previews succeeded in both profiles without creating checkouts. |
| `1229ef1` | The linked default installed the three selected skill files in Codex and Claude, with exact source parity. |
| `38b7c31` | MT Stack passed LUKS target and format-consent checks, then provisioned and reopened a separate 192 MiB fixture. Receipt removal preserved its contents. |
| `4179749` | Linux CLI Setup used the selected Programming Prompts checkout and Agent Command Center installed its tracker and Kitty help from a custom checkout parent. |

The framework passed install, reconfigure, and uninstall. Selected Kitty and
Claude Code Status Bar components installed successfully. The taskbar status,
standalone TTS and model-free LM Studio installs returned success. Owner tests
passed for Kitty (23), LM Studio (30), TTS (39), and the taskbar installer (106).
The guest responded to the configured workspace shortcut.

Separately, the local hub suite passed after the VM runner update (`f61a63e`)
and the component diagnostic repair (`62b263d`). Both `--all --dry-run` plans
matched the registry order for all 12 linked owners and 22 workstation owners.
Across 23 distinct owners, all 210 invalid selections returned exit 2 without
planning an action. The Codex fork's installer fixture passed with simulated
binaries.

Catalog reads marked the bundled `safe_system_action.sh` executable in 12 of
the audited checkouts. The shared loader produced mode changes from `100644`
to `100755`. The file contents, checked-out revisions, and isolated user state
matched their baselines. The framework owns the loader and its generated copies.

The VM stopped responding during the native Codex build. A current build
result, Code Mode IPC check, the updated discovery runner, and the remaining
desktop runtime checks still require a responsive guest. Authenticated provider
accounts and optional LLM models remain untested in this run.

## Public release on 2026-11-25

MT Stack was published from a reviewed source snapshot at
[mikaeltorni/mt_stack](https://github.com/mikaeltorni/mt_stack) on `master`.
An anonymous clone matched the reviewed source tree and contained no bundled
owner repositories. The default workstation profile resolves 53 component IDs
across 13 public owners. Programming Prompts is a content source consumed by
Linux CLI Setup and Programming Setup.

### Seven optional public owners

The seven repositories below were added to both MT Stack profiles as optional
owners with their own standalone installers. Each was cloned anonymously in
the Ubuntu 24.04.5 guest. Their first commits contain the MIT license and a
disclaimer, and the rewritten history retains the original commit timestamps
and parent relationships.

| Repository | Verified release revision | Ubuntu VM verification |
| --- | --- | --- |
| `linux_installation_scripts_functions` | `33d7d13` | Component lifecycle, installer modules and standalone deployment |
| `claude_code_status_bar` | `9ec8bfc` | Installer and status-line tests, 24 passed and 1 skipped |
| `linux_taskbar_agentic_coding_cli_status_bar` | `c706ddb` | 324 Rust tests and 106 installer assertions |
| `linux_kitty_terminal_description` | `ba1fdc2` | Standalone checks and 8 tests |
| `linux_lmstudio_local_agents` | `81fedf2` | 30 tests including the clean-user Rust cache path |
| `linux_codex_claude_code_tts_announcements` | `55b681d` | 25 tests including the standalone install |
| `linux_luks_configuration` | `b9c6920` | 9 checks and encrypted data preservation using a disposable VM disk |

The records below describe earlier work and test environments. Visibility and
revision statements in those records apply to their audit dates.

## Earlier workstation and repository checks

The opt-in `--workstation` profile keeps workstation owner checkouts separate
from the public registry. It reuses external Git checkouts or, with explicit
`--fetch`, clones them with the workstation owner's configured Git access.
Foundation packages and GNOME configuration precede the desktop and
programming tools. The coding CLI setup, Agent Command Center, and Phrase Automation remain opt-in.

Workstation validation cloned the 13 default owners from GitHub with
authenticated Git discovery. On the Ubuntu 24.04.5 X11 VM, MT Stack
`81d83ed` and Programming Setup `78e41af` ran the complete default profile
twice with separate owner checkouts and no `installation_scripts` checkout.
The first run fetched the public prompt source. Installed-state checks found
52 of 53 default components and nine active GNOME extensions. The VM lacks a
mouse Back button for the remaining tiling component. Both runs retained the
guest boot ID and the existing pointer size setting. The validation used
local commits for the hub and Programming Setup fixes.

Audited 2026-10-22 against the owner's current public GitHub inventory and each
linked repository's metadata. `mt_stack` is a central hub on `master`, not a
container for project source. Its active registry links only these five public
Linux setup projects. Their default branch names remain independent of the hub.

| Public owner | Default branch | Published HEAD at audit | Local standalone installer fix |
| --- | --- | --- | --- |
| [programming_prompts](https://github.com/mikaeltorni/programming_prompts) | `master` | `18068f78ada5e1b9ad7fbc531cee806a0eb41d2b` | `54ae47b7813c7d9018dbcd89422158ec6925d54d` |
| [codex](https://github.com/mikaeltorni/codex) | `main` | `99fcf7b19a30652da9363581d4fdb95241e112ca` | `537c4d546964617d12553b16309998f14e65da2a` |
| [linux_automatic_window_tiling](https://github.com/mikaeltorni/linux_automatic_window_tiling) | `master` | `f28ac8c4376d3edb30d5d7f96cf4c638ad4ae2f0` | `9a933c2245d590bf290a0c1db19c1ffbf121cc34` |
| [linux_taskbar_window_count](https://github.com/mikaeltorni/linux_taskbar_window_count) | `master` | `1c20a2709864f664fa1a5a55f09864192654d986` | Existing standalone installer; unchanged |
| [linux_taskbar_monitor](https://github.com/mikaeltorni/linux_taskbar_monitor) | `master` | `1ea6f7089c86e9ceac33b99b652bce506ad26d18` | `cc30520e60193678bdacc34a0c74741c8d8ddc09` |

## Local delivery and publication

All source changes are committed and merged into each owner's local default
branch. This task did not push, publish, rename or change visibility on GitHub.
A private GitHub remote exists; this task did not push it or change its remote default branch. The local hub default remains master. The source snapshots and private extractions from the
initial implementation were removed from its current tree; history was not rewritten.
Commit `812d011` still contains the private repository snapshots under
`repositories/`. **Do not publish the existing Git history or make its private
remote public.** An explicitly authorized history cleanup or reviewed clean-history
release must precede publication. Current-tree installer checks do not audit or
remove historical private content.
Only ignored caches remained after that removal, and those artifacts were moved
outside the live hub into its task checkout's temporary directory.

The active installation flow clones/reuses `~/projects/<owner>` (or an explicit
external `--projects-dir`), verifies its Git origin, and runs its own `install.sh`.
Existing checkout contents and branches are retained. There are no embedded
owners, submodules, fallback private clones, or private CLI installer copies in
the hub. The hub does not install a separately cloned shared framework.

The public prompt owner now has native skill components; the public Codex owner
has its own source-build component. Tiling and monitoring carry their required
MIT installer support in their own `.installer-support/` directories, including
standalone selection export fixes. The support's original license and provenance
are retained there. None requires access to a private repository. Badge
installation was already self-contained.

A further prompt-owner regression verified real repeated Codex/Claude skill
installation and found that unknown explicit component IDs silently succeeded.
The prompt-owned runtime now validates component membership before any install
effects; the retained rejection check preserves existing skills and user files.

At the initial audit, these owner changes were local and unpublished. The final
follow-up verified that public prompts/Codex still lack their new root entrypoint,
while tiling and monitoring now publish their prepared standalone support.
This follow-up did not perform those publications; its new repairs remain local. The hub detects
a missing root installer and stops with a publication explanation. Existing local
owners are usable now. Successful fixture clone tests verify orchestration; they
do not claim that unpublished commits are served by GitHub.

## Pending candidates and exclusions

`linux_codex_claude_code_setup` and `linux_installation_scripts_functions` are
still private and excluded from the active registry. Do not add a private clone
URL, copy their repositories into the hub, or change visibility automatically.
The CLI setup may join the hub after the owner explicitly publishes it and its
required dependencies pass the public standalone criteria.

Other private setup projects remain outside this migration. Public repositories
unrelated to this Linux setup chain are also excluded: `coding_tools`,
`prompt_engineering_for_software_development`, `prompt_challenge_generator`,
`luna_prompts_contest_solutions`, and `FluxImageGenerationAgentSystem`.

`linux_git_folder_counts` is published privately on GitHub with default branch
`master` and immutable ID `R_kgDOVznghw`. The owner has an
MIT license, the stack disclaimer, and an offline-capable shared installer
support package. The GTK modules display red unpushed and light-purple
off-master counts before repository names. The owner tests cover GTK 3 and
GTK 4 choosers, GNOME Files list and grid views, and installer lifecycle.
An isolated hub fixture also exercised cloning, selection, detection,
reconfiguration, and removal using the real owner. Active registration
requires its verified public GitHub repository ID and default branch.

## Standalone migration preparation

On 2026-11-19 GitHub reported private visibility for the 22 additional owners
in the migration inventory. Their active registration is pending. In an
isolated hub fixture, 21 of those owners were cloned from their actual local
default-branch trees using a Git URL rewrite, discovered through their
`install.sh`, and reused offline. LUKS Configuration was tested separately
inside a disposable guest. The hub fixture verified routing and component
discovery. A clean GitHub install
still needs accessible owner releases and installation validation.

Window Selection Indicator now detects its disabled outline as absent.
Active Monitor Placement has standalone installation documentation and a
disclaimer. Task Workspaces and the two CLI setup and status-bar owners
received installer test updates. The TTS owner keeps install banners out of
component discovery. These changes were prepared locally.

Agent Command Center delegates required setup to CLI Setup and Window
Selection Indicator. Linux Configuration Setup now delegates its existing
Active Monitor Placement component to the standalone installer when a sibling
checkout is present. Its bundled fallback keeps the original installer
usable while the owner is private. Isolated tests cover both paths.
LUKS runtime checks ran in an isolated Ubuntu 24.04 QEMU/KVM guest with a
dedicated 192 MiB disk. Commit `defa34f` fixes a baseline failure where the
standalone installer formatted the test disk even after it warned that
consent was missing. The repaired installer rejected missing consent and
incorrect device confirmation, and passed explicit install, detection,
closed-volume reconfiguration, and receipt-only removal with data retained.
The host installer path was exercised only by static checks.

MT Stack suppresses reboot requests made by child installers that honor the
original chain's suppression flags. Each owner continues to implement its own
installation operations.

## Checks and future maintenance

Hub tests cover external public-URL fixture clones, clone deadline cleanup in
both profiles, unchanged reuse, offline rejection, malformed selections,
unrelated origins, paths inside the hub,
component discovery/selection and terminal interaction. All five real local
owners exposed their component lists through the hub with `--offline`.
The 2026-10-23 Ubuntu 24.04.5 / GNOME 46 X11 VM run additionally verified
all-five installation, repeat installation, real owner menu cancellation and
component application, both tiling shortcuts, correct workspace badge counts,
and live monitor metrics/popups. Codex and its companion were built from source;
the installed Code Mode IPC evaluated `6 * 7` to `42`. Both executable names
worked in a fresh login shell and the existing desktop terminal. No authenticated
model request, actual quota-reset event, reboot or host desktop reload was tested.

Demonstrated defects were repaired in their owners and redeployed to the VM:

| Owner | Local repair commits |
| --- | --- |
| tiling | `889f43b` unknown-selection rejection; `c86b86f` stream-safe export |
| badges | `c24f983` GNOME-compatible text shadow |
| prompts | `925cbc8` stream-safe export; `7c5af67` successful menu cancellation |
| monitor | `534b532` stream-safe export; `532b953` explicit framework fallback; `e041993` deferred interactive deployment; `584c60c` preservation of existing patches |

The reproducible VM runner commands and coverage limits are in the root README.
All these fixes are committed and merged into local owner default branches.
They have not been pushed by this task.

## Final audit after VM removal

The VM is no longer available; no reconnect or new desktop run was attempted.
Local hub and all five owner installer checks were rerun. Follow-up repairs are
`1b5c5b9` (hub incompatible component options), `d9bc8bf` (tiling fixtures preserve
editor symlinks), and `24bbaa7` (monitor rejects malformed action operand counts
before download or desktop effects). Each has a saved failing regression and
passing retained checks, and is merged into its owner's local `master`.

The five public GitHub identities, public visibility and owner default branches
were rechecked against the registry. Published tiling HEAD was `3134e7f` and
monitor HEAD was `c8e10e7`; both included their standalone support. The GitHub
contents API returned 404 for root installers in prompts and Codex. The hub itself remains private remotely;
its local default is `master`. No push, visibility change or history rewrite
was performed. Native Codex and live GNOME coverage above describe the earlier
VM run; the final argument/fixture changes have local verification only.

SEO maintenance is delegated by the short instruction in `AGENTS.md` to the
private `seo_optimization/AGENTS.md` workflow. No scorecard or SEO policy is copied
into this public-facing hub, and no published SEO score is claimed for this
unpublished local repository.

## 2026-10-25 installer lifecycle preparation (local only)

The hub now uses the maintained aggregate component menu: arrow/Space selection,
per-owner details, reconfiguration, removal and cancellation. CLI and menu actions
share one execution path. `--all`, `--detect`, `--export-selection`,
`--reconfigure OWNERS` and `--uninstall OWNERS` complement named selection;
repeated `--components OWNER=IDs` preserves exact selections for several owners.
The README documents empty selections and maintenance defaults.

Nineteen private candidate installers and four public shared-support owners now
carry the same generated MIT support subset; Window Count retains its compatible
native adapter. The private framework owner maintains the exporter, source
manifest, license and regressions. Bundled support resolves offline by default,
with explicit development/old-chain overrides retained. These changes remove
required private framework downloads; project runtime/provider dependencies
remain owner-specific. No private application source was embedded in this hub.

Phrase Automation retains a complete MIT grant and a separate compatible
disclaimer. Its repository remains private. The admission contract in AGENTS.md
requires this shared lifecycle and clean-checkout verification for future owners.

Public root-entrypoint fixtures cover malformed/unknown/duplicate/conflicting
requests before effects, state preservation, install/reconfigure/removal, and
side-effect-free discovery/export. Real PTYs verify selection, nested screens,
cancellation and exact CLI action parity. Repairs include strict-Bash cancellation,
stream-safe JSON export, detector diagnostics outside query output, planning
before log pipes, and read-only status previews that do not build native tools.
The framework retained suite passed 215 tests; the original setup-chain component
and repository-manifest suite passed 43 tests. Owner-specific retained suites and
build checks are recorded in the private maintenance evidence.

This run used isolated homes, temporary state and mocked external actions.
LUKS checks were static only. No host power helper, full OS installation, live
extension-code deployment, authenticated model request or new full Codex build
was executed. Earlier VM evidence above remains bound to that earlier revision.

GitHub metadata was freshly checked by immutable identity: five active public
links, twenty private roadmap candidates/framework projects and the private hub.
All implementation commits were merged into local owner default branches; no
push, publication, visibility change or history rewrite was performed. The
historical private-snapshot publication blocker remains unresolved.


The final old-chain integration check additionally reproduced safe shared-router
owners being classified as atomic by `installation_scripts`' legacy source
probe. Owner commit `2913687` now recognizes both `component_main` and
`isc_route_readonly_args`, including delegated standalone wrappers; documentation
commit `1658a38` records that boundary. A saved public aggregate-discovery fixture
retains router/delegated/legacy component IDs and defaults while proving atomic
installers are never probed. It and all 43 retained component/manifest tests pass.
All nineteen affected private owner entrypoints also pass the static awareness
check without executing any installer. These original-orchestrator commits were
merged locally; its unrelated README, dependency and manifest drafts were retained.

## Component prerequisite audit

The hub plans missing required components before their consumers and reuses
installed bases. The public profile covers selected agent displays, usage
monitors, and the Claude title hook. The linked profile resolves tmux and
Kitty through the base package installer only when those components are
required. Workstation dependencies include tmux, Kitty, and Monitor Window Hotkeys. TTS provisions only the runtime for the selected hook
and supports standalone speech installation.

Verified local changes using isolated homes, owner-interface fixtures, a real
terminal selection, and a fresh TTS checkout with a fixture CLI installer.

### Agent Command Center native verification on 2026-12-05

Ubuntu 24.04.5 with GNOME on X11 started with Node.js 18.19.1. The
`--workstation --offline --select agent_command_center` run installed Node.js
22.23.5 and npm 10.9.9 through Linux Installations Setup before Linux CLI Setup
installed Cline. It finished with the ACC tracker service active, the monitor
tmux session available, and working version commands for Codex, Claude Code,
Cline, Grok, opencode, and Vibe. The next preview reused Node.js. The test
used staged owner checkouts and downloaded the native packages with the
guest's network connection. The full hub fixture suite also passed.

## Canonical checkout names on 2026-12-08

The public hub checkout is `mt_stack`. The archived predecessor is a separate
GitHub repository with its own immutable ID. Keep their histories and local
directories separate.

| Former directory | Current checkout name |
| --- | --- |
| `agent_command_center` | `linux_agent_command_center` |
| `claude_code_status_bar` | `linux_coding_agents_status_bar` |
| `seo_optimization` | `repo_seo_optimization` |

The public [Repository SEO Optimization registry](https://github.com/mikaeltorni/repo_seo_optimization)
records current names and prior aliases by GitHub ID. Earlier entries in this
migration record describe the repository names and visibility at the time.
Use the [checkout verification guide](https://github.com/mikaeltorni/repo_seo_optimization#verify-a-renamed-checkout)
before moving a physical checkout, particularly if it has registered worktrees.

[Repository SEO Optimization](https://github.com/mikaeltorni/repo_seo_optimization) is a Mt_stack maintenance repository. Its scorecards and publication evidence are in scope for stack review. It is registered as metadata-only because it has no installer, and has no selectable installer components.
