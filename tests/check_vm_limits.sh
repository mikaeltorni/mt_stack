#!/usr/bin/env bash
# Verify actual systemd limits without running any desktop installers.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/tests"
cp "$(dirname "$0")/check_vm_stack.sh" "$tmp/tests/"
# Keep the fixture lock private even when the real installer is running.
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=/run/user/$(id -u)/bus}"
export XDG_RUNTIME_DIR="$tmp"
export MT_STACK_VM_TEST=1 MT_STACK_PROJECTS_DIR="$tmp/projects" CARGO_BUILD_JOBS=12
cat > "$tmp/install.sh" <<'PROBE'
set -eu
group=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
[[ $(cat "$group/memory.max") == 8589934592 ]]
if [[ $* == *--workstation* ]]; then
  [[ $(cat "$group/memory.high") == 8053063680 ]]
  [[ $(cat "$group/memory.swap.max") == 2147483648 ]]
else
  [[ $(cat "$group/memory.high") == 6442450944 ]]
  [[ $(cat "$group/memory.swap.max") == 1073741824 ]]
fi
[[ $CARGO_BUILD_JOBS == 1 && $CARGO_PROFILE_RELEASE_DEBUG == 0 ]]
[[ $CARGO_PROFILE_RELEASE_LTO == off && $CARGO_PROFILE_RELEASE_OPT_LEVEL == 1 ]]
if flock -n "$XDG_RUNTIME_DIR/mt-stack-build.lock" true; then exit 1; fi
echo "$*" >> "$MT_STACK_PROJECTS_DIR.calls"
exit "${PROBE_STATUS:-0}"
PROBE
for phase in install-codex install-desktop install-five install-all install-workstation install-workstation-all; do
  bash "$tmp/tests/check_vm_stack.sh" "$phase"
done
[[ $(wc -l < "$tmp/projects.calls") == 8 ]]
[[ $(grep -Fxc -- "--projects-dir $tmp/projects --offline --select linux_codex_claude_code_setup,codex,linux_automatic_window_tiling,linux_taskbar_window_count,linux_taskbar_monitor" "$tmp/projects.calls") == 2 ]]
grep -Fx -- "--projects-dir $tmp/projects --offline --workstation --default" "$tmp/projects.calls"
grep -Fx -- "--projects-dir $tmp/projects --offline --workstation --all" "$tmp/projects.calls"
status=0
PROBE_STATUS=17 bash "$tmp/tests/check_vm_stack.sh" install-codex || status=$?
[[ $status == 17 ]]
