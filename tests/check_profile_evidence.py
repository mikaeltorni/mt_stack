"""Check the documented profile against the public registry and dependency graphs."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
linked = {row["name"]: row for row in json.loads((root / "repositories.json").read_text())}
profile = json.loads((root / "workstation.json").read_text())
guide = (root / "docs/workstation-profile.md").read_text()
evidence = (root / "docs/verification.md").read_text()
defaults = {(row["name"], component) for row in profile
            for component in row.get("default_components", [])}
owners = {name for name, component in defaults}
summary = f"{len(defaults)} defaults across {len(owners)} owners"
assert summary in evidence, summary
edges = set()
aliases = {"linux_agent_command_center": "ACC", "linux_keyboard_workflows": "Keyboard"}
for row in profile:
    name = row["name"]
    assert row.get("requires") == linked[name].get("requires"), name
    for field in ("setup_requires", "install_requires"):
        assert sorted(row.get(field, [])) == sorted(linked[name].get(field, [])), (name, field)
    for target, sources in row.get("requires", {}).items():
        edges.update((source, target) for provider, source in sources)
    for provider, source in row.get("setup_requires", []):
        edges.add((source, aliases[name]))
    for provider in row.get("install_requires", []):
        edges.add((aliases[provider], aliases[name]))
shown = set(re.findall(r"^    (\w+) --> (\w+)", guide, re.MULTILINE))
assert edges == shown, (edges - shown, shown - edges)
print(f"PASS profile evidence, {summary}, {len(edges)} dependencies")
