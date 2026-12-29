# How MT Stack Works

How the hub, its two profiles and the separate project repositories fit together.

[Back to the MT Stack README](../README.md)

## The hub and its owners

## Installer architecture

```mermaid
flowchart TD
    Registry["repositories.json · linked projects"] --> Hub
    Profile["workstation.json · desktop profile"] --> Hub
    Input["Menu or CLI selection"] --> Hub["MT Stack · install.sh"]
    Hub --> Preview["Dry run · commands and warnings"]
    Hub -->|Install| Checkout["Reuse a checkout or clone when allowed"]
    Checkout --> Check{"Prerequisites detected?"}
    Check -->|Yes| Owner["Selected project installer"]
    Check -->|No| Base["Run prerequisite installer and verify"]
    Base -->|Verified| Owner
    Base -->|Failed| Stop["Stop dependent installation"]
    Owner --> System["Packages, user settings or extensions"]
```

The registry lists public sources and linked defaults. The workstation
profile changes the selection and defaults. The menu may fetch checkouts
before you select anything so it can list components. A dry run skips
cloning and flags unavailable catalogs.

When you run `bash install.sh`, the hub finds or clones each selected project
as a separate checkout next to this one, then hands the work to that
project's own installer using a shared command set (`--list-components`,
`--select`, `--default`, `--detect`, `--uninstall` and friends). Existing
checkouts are reused as-is: the hub never pulls, resets or merges them, so
local changes stay yours. Cross-project prerequisites are detected first and
installed through the project that owns them only when they are missing.

You can also run a project's installer directly with the same component
IDs. Check its README first for any prerequisites the hub normally handles.

## How the projects work together

[Programming Prompts](https://github.com/mikaeltorni/programming_prompts) supplies
the skills, Linux CLI Setup installs them for Codex and Claude, and Programming
Setup installs them for Cursor. The Codex fork provides the independently
selectable coding runtime.

Several GNOME enhancements work independently. For example, tiling arranges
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
