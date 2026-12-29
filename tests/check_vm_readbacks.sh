#!/usr/bin/env bash
# Exercise VM assertions with fake menus and desktop commands only.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/tests"
cp "$(dirname "$0")"/check_vm_{stack.sh,menu_apply.py} "$tmp/tests/"
export HOME="$tmp" PATH="$tmp:$PATH" MT_STACK_VM_TEST=1
cat > "$tmp/install.sh" <<'MENU'
case "$3" in
 linux_automatic_window_tiling) component=per_app_widths ;;
 linux_taskbar_window_count) component=badge_position ;;
 linux_taskbar_monitor) component=rm_refresh_interval ;;
 *) exit 2 ;;
esac
echo '[enter] apply'
read -r
echo "Installing component: ($component)"
MENU
cat > "$tmp/gsettings" <<'GET'
#!/bin/bash
key=${!#}
if [[ "$key" == "${STALE:-}" ]]; then echo false; exit; fi
case "$key" in
 application-preferred-widths) echo "['kitty:1300']" ;;
 badge-position) echo "'bottom-right'" ;;
 refreshtime) echo 0.5 ;;
 focus-new-windows) echo "'strict'" ;;
 show-banners) echo true ;;
 *) exit 2 ;;
esac
GET
cat > "$tmp/gnome-extensions" <<'INFO'
#!/bin/bash
[[ "$*" == "info screenshot-no-notification@local" ]] || exit 2
echo "State: ${EXTENSION_STATE:-ACTIVE}"
INFO
chmod +x "$tmp/gsettings" "$tmp/gnome-extensions"
python3 "$tmp/tests/check_vm_menu_apply.py"
for key in application-preferred-widths badge-position refreshtime; do
  if STALE="$key" python3 "$tmp/tests/check_vm_menu_apply.py" >"$tmp/output" 2>&1; then
    echo "Accepted stale $key" >&2
    exit 1
  fi
  grep -F "$key" "$tmp/output"
done
phase=(bash "$tmp/tests/check_vm_stack.sh" workstation-focus-notifications)
"${phase[@]}"
for key in focus-new-windows show-banners; do
  if STALE="$key" "${phase[@]}"; then exit 1; fi
done
if EXTENSION_STATE=INACTIVE "${phase[@]}"; then exit 1; fi
