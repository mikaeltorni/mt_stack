"""Check the documented profile against the public registry and dependency graphs."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
registry = json.loads((root / "repositories.json").read_text())
linked = {row["name"]: row for row in registry}
profile = json.loads((root / "workstation.json").read_text())
guide = (root / "docs/workstation-profile.md").read_text()
evidence = (root / "docs/verification.md").read_text()
defaults = {(row["name"], component) for row in profile
            for component in row.get("default_components", [])}
owners = {name for name, component in defaults}
summary = f"{len(defaults)} defaults across {len(owners)} owners"
assert f"The current workstation profile selects **{summary}**." in evidence, summary
historical = json.loads((root / "tests/workstation-defaults-f5a6758.json").read_text())
previous = {(name, component) for name, ids in historical.items() for component in ids}
assert len(previous) == 55 and len(historical) == 13
additions = {("linux_configuration_setup", component)
             for component in ("hide_notification_banners", "new_window_focus")}
assert defaults == previous | additions, (defaults - previous, previous - defaults)
assert len(defaults) == sum(len(row.get("default_components", [])) for row in profile)
history = " ".join(evidence.split("## Historical Ubuntu checks", 1)[1].split())
assert ("The November run covered 55 defaults. Compared with `f5a6758`, the current "
        "profile adds `hide_notification_banners` and `new_window_focus`.") in history
migration = (root / "MIGRATION.md").read_text()
record = migration.split("## Fresh workstation and favorites verification on 2026-11-27", 1)[1]
record = " ".join(record.split("\n## ", 1)[0].split())
assert "Hub commit `f5a6758`" in record
assert "exported and detected all 55 defaults across 13 owners." in record

providers = {
    "linux_installations_setup": {"terminal", "tmux", "nodejs"},
    "linux_monitor_window_hotkeys": {"monitor_window_hotkeys"},
    "linux_codex_token_counter_dep": {"token_counter"},
    "linux_codex_claude_code_setup": {
        "cline_cli", "codex_cli", "claude_code", "grok_cli", "qwen_cli",
        "openrouter_cli", "opencode_cli", "vibe_cli",
    },
}
expected_provider = {source: name for name, sources in providers.items() for source in sources}
assert all(f"https://github.com/mikaeltorni/{name})" in guide for name in providers)
assert len(linked) == len(registry)
assert len(profile) == len({row["name"] for row in profile})
edges = set()
aliases = {"linux_agent_command_center": "ACC", "linux_keyboard_workflows": "Keyboard"}
for row in profile:
    name = row["name"]
    assert row.get("requires") == linked[name].get("requires"), name
    for field in ("setup_requires", "install_requires"):
        assert sorted(row.get(field, [])) == sorted(linked[name].get(field, [])), (name, field)
    for target, sources in row.get("requires", {}).items():
        for provider, source in sources:
            assert provider == expected_provider[source], (name, target, provider, source)
            edges.add((source, target))
    for provider, source in row.get("setup_requires", []):
        assert provider == expected_provider[source], (name, provider, source)
        edges.add((source, aliases[name]))
    for provider in row.get("install_requires", []):
        edges.add((aliases[provider], aliases[name]))
shown = set(re.findall(r"^    (\w+) --> (\w+)", guide, re.MULTILINE))
assert edges == shown, (edges - shown, shown - edges)
print(f"PASS profile evidence, {summary}, {len(edges)} dependencies")
