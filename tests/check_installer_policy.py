"""Require the shared installer protocol at the hub's admission boundary."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
text = (root / 'AGENTS.md').read_text()
for requirement in ('## Installer framework contract', '--list-components', '--select', '--uninstall', '--reconfigure', '--detect', '--export-selection', 'same operations', 'generated', 'private download'):
    assert requirement in text, requirement
assert 'Never push' in text and 'private candidates' in text
print('PASS: framework compatibility, menu/CLI parity and private-public boundary documented')

# Use an empty projects directory so even a missing guard cannot reach a real owner.
import os
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as projects:
    env = dict(os.environ, MT_STACK_PROJECTS_DIR=projects)
    env.pop("MT_STACK_VM_TEST", None)
    result = subprocess.run(
        [sys.executable, str(root / "tests/check_owner_contracts.py")],
        env=env, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode != 0 and "disposable VM" in result.stderr, result.stderr[:300]
    assert not list(Path(projects).iterdir())
print("PASS: full owner checks require explicit disposable VM confirmation")
