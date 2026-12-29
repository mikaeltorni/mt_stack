"""Compare trusted local owner discovery with both offline hub profiles."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = Path(os.environ.get("MT_STACK_PROJECTS_DIR", "~/projects")).expanduser().resolve()
HUB = ["bash", ROOT / "install.sh", "--projects-dir", PROJECTS, "--offline"]
MAX_QUERIES = 4


def query(directory, command):
    """Run a discovery command without the caller's desktop or credentials.
    Parameters: directory - checkout to query, command - public installer arguments.
    Returns: the complete machine-readable stdout.
    """
    print(f"directory={directory} command={command}", file=sys.stderr)
    with tempfile.TemporaryDirectory() as home:
        env = dict(HOME=home, USER=os.environ["USER"], PATH="/usr/bin:/bin",
                   INSTALLER_NO_REBOOT="1", PYTHONDONTWRITEBYTECODE="1",
                   PROGRAMMING_PROMPTS_DIR=str(PROJECTS / "programming_prompts"))
        result = subprocess.run(command, cwd=directory, env=env, stdin=subprocess.DEVNULL,
                                text=True, capture_output=True, timeout=120)
    assert result.returncode == 0, (command, result.stderr[-1200:])
    print(f"stdout=<{len(result.stdout)} metadata characters>", file=sys.stderr)
    return result.stdout


def discover(name, selectable, overrides):
    """Check that the hub applies only the registered default overrides.
    Parameters: name - registered checkout name, selectable - whether the hub exposes it, overrides - profile defaults or None.
    Returns: component IDs mapped to their standalone defaults.
    """
    print(f"name={name} selectable={selectable} overrides={overrides}", file=sys.stderr)
    routed = query(ROOT, [*HUB, "--list-components", name]) if selectable else None
    direct = query(PROJECTS / name, ["bash", "install.sh", "--list-components"])
    fields = [line.split("\t") for line in direct.splitlines()]
    assert fields and all(len(row) >= 3 and row[0] and row[2] in ("on", "off")
                          for row in fields), name
    defaults = {row[0]: row[2] == "on" for row in fields}
    assert len(fields) == len(defaults), name
    if routed is not None:
        if overrides:
            for row in fields:
                row[2] = "on" if row[0] in overrides else "off"
        assert [line.split("\t") for line in routed.splitlines()] == fields, name
    print(defaults, file=sys.stderr)
    return defaults


if os.environ.get("MT_STACK_VM_TEST") != "1":
    sys.exit("This check invokes the LUKS installer. Use a disposable VM with verified backups "
             "and an attached test disk, then set MT_STACK_VM_TEST=1.")

linked = json.loads((ROOT / "repositories.json").read_text())
workstation = json.loads((ROOT / "workstation.json").read_text())
owners = {row["name"]: not row.get("dependency_only") for row in linked
          if row["kind"] == "linked" and row.get("installer")}
catalog = {}
failures = {}
with ThreadPoolExecutor(max_workers=min(MAX_QUERIES, len(owners))) as pool:
    jobs = {pool.submit(discover, row["name"], owners[row["name"]], row.get("default_components")):
            row["name"] for row in linked if row["name"] in owners}
    for job in as_completed(jobs):
        name = jobs[job]
        if job.exception():
            failures[name] = str(job.exception())
            print("FAIL", name, failures[name], flush=True)
        else:
            catalog[name] = job.result()
            print("PASS", name, flush=True)
assert not failures, failures

for profile, flags in ((linked, []), (workstation, ["--workstation"])):
    exported = json.loads(query(ROOT, [*HUB, *flags, "--export-selection"]))
    assert exported["scope"] == "master" and exported["schema_version"] == 1
    expected = {}
    for row in profile:
        name = row["name"]
        if row.get("dependency_only"):
            continue
        direct = catalog[name]
        overrides = row.get("default_components", [])
        assert set(overrides) <= direct.keys(), name
        for target, sources in row.get("requires", {}).items():
            assert target in direct, (name, target)
            for provider, component in sources:
                assert component in catalog[provider], (name, provider, component)
        for provider, component in row.get("setup_requires", []):
            assert component in catalog[provider], (name, provider, component)
        for provider in row.get("install_requires", []):
            assert owners[provider], (name, provider)
        expected[name] = {
            "enabled": int(bool(overrides) if flags else row["default"]),
            "components": {key: {"on": int(key in overrides if overrides else default),
                                 "uninstall": 0} for key, default in direct.items()},
        }
    assert exported["repos"] == expected, (flags, [name for name in expected.keys() | exported["repos"].keys()
                                                   if expected.get(name) != exported["repos"].get(name)])
    print("PASS", flags, len(expected), "owner exports")
