#!/usr/bin/env bash
# Exercise VM assertions with fake menus and desktop commands only.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/tests" "$tmp/settings" "$tmp/original" "$tmp/already-applied"
cp "$(dirname "$0")"/check_vm_{stack.sh,menu_apply.py} "$tmp/tests/"
export HOME="$tmp" PATH="$tmp:$PATH" MT_STACK_VM_TEST=1
cat > "$tmp/defaults" <<'DEFAULTS'
application-preferred-widths=['kitty:1300']
badge-position='bottom-right'
refreshtime=0.5
focus-new-windows='strict'
show-banners=true
DEFAULTS
printf '%s\n' "['kitty:950']" > "$tmp/settings/application-preferred-widths"
printf '%s\n' "'bottom-right'" > "$tmp/settings/badge-position"
cp -a "$tmp/settings/." "$tmp/original/"
cat > "$tmp/install.sh" <<'MENU'
set -eu
case "$3" in
 linux_automatic_window_tiling) component=per_app_widths key=application-preferred-widths ;;
 linux_taskbar_window_count) component=badge_position key=badge-position ;;
 linux_taskbar_monitor) component=rm_refresh_interval key=refreshtime ;;
 *) exit 2 ;;
esac
echo '[enter] apply'
read -r
echo "Installing component: ($component)"
if [[ "$key" != "${NO_OP:-}" ]]; then
  sed -n "s/^$key=//p" "$HOME/defaults" > "$HOME/settings/$key"
fi
[[ "$key" != "${FAILED_MENU:-}" ]]
MENU
cat > "$tmp/gsettings" <<'SETTINGS'
#!/bin/bash
set -eu
if [[ "$1" == --schemadir ]]; then shift 2; fi
key=$3
case "$1" in
 get)
   if [[ "$key" == "${STALE:-}" ]]; then echo false
   elif [[ -f "$HOME/settings/$key" ]]; then cat "$HOME/settings/$key"
   else sed -n "s/^$key=//p" "$HOME/defaults"
   fi ;;
 set)
   if [[ "$key" != "${FAILED_SEED:-}" ]]; then printf '%s\n' "$4" > "$HOME/settings/$key"; fi ;;
 reset) rm -f "$HOME/settings/$key" ;;
 *) exit 2 ;;
esac
SETTINGS
cat > "$tmp/dconf" <<'DCONF'
#!/bin/bash
set -eu
[[ "$1" == read ]] || exit 2
key=${2##*/}
if [[ -f "$HOME/settings/$key" ]]; then cat "$HOME/settings/$key"; fi
DCONF
cat > "$tmp/gnome-extensions" <<'INFO'
#!/bin/bash
[[ "$*" == "info screenshot-no-notification@local" ]] || exit 2
echo "State: ${EXTENSION_STATE:-ACTIVE}"
INFO
chmod +x "$tmp/gsettings" "$tmp/dconf" "$tmp/gnome-extensions"
menu=(python3 "$tmp/tests/check_vm_menu_apply.py")
keys=(application-preferred-widths badge-position refreshtime)
for key in "${keys[@]}"; do
  sed -n "s/^$key=//p" "$tmp/defaults" > "$tmp/already-applied/$key"
done
for starting_state in original already-applied; do
  cp -a "$tmp/$starting_state/." "$tmp/settings/"
  "${menu[@]}" >"$tmp/output" 2>&1
  for component in per_app_widths badge_position rm_refresh_interval; do
    grep -F "menu applies $component through the hub" "$tmp/output"
  done
  diff -ru "$tmp/$starting_state" "$tmp/settings"
  for key in "${keys[@]}"; do
    if NO_OP="$key" "${menu[@]}" >"$tmp/output" 2>&1; then
      echo "Accepted no-op menu for $key ($starting_state)" >&2
      exit 1
    fi
    grep -F "menu readback for $key" "$tmp/output"
    diff -ru "$tmp/$starting_state" "$tmp/settings"
  done
done
cp -a "$tmp/original/." "$tmp/settings/"
rm -f "$tmp/settings/refreshtime"
if FAILED_SEED=badge-position "${menu[@]}" >"$tmp/output" 2>&1; then exit 1; fi
grep -F 'seed readback for badge-position' "$tmp/output"
diff -ru "$tmp/original" "$tmp/settings"
if FAILED_MENU=refreshtime "${menu[@]}" >"$tmp/output" 2>&1; then exit 1; fi
grep -F 'linux_taskbar_monitor' "$tmp/output"
diff -ru "$tmp/original" "$tmp/settings"
phase=(bash "$tmp/tests/check_vm_stack.sh" workstation-focus-notifications)
"${phase[@]}"
for key in focus-new-windows show-banners; do
  if STALE="$key" "${phase[@]}"; then exit 1; fi
done
if EXTENSION_STATE=INACTIVE "${phase[@]}"; then exit 1; fi
