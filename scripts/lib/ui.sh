#!/usr/bin/env bash
# Shared UI helpers: color handling + pleasant logging. Source this file.
# Bash 3.2 compatible (macOS default). No associative arrays / no ${x,,}.

UI_COLOR="auto"     # auto | always | never
_ui_use_color=0

ui_supports_color() {
  [ -t 1 ] || return 1
  local n
  n=$(tput colors 2>/dev/null || echo 0)
  [ "${n:-0}" -ge 8 ]
}

# ui_init <when>  — when in {auto,always,never,on,off,yes,no,true,false}
ui_init() {
  case "${1:-auto}" in
    always|on|yes|true) UI_COLOR="always" ;;
    never|off|no|false) UI_COLOR="never" ;;
    *)                  UI_COLOR="auto" ;;
  esac

  case "$UI_COLOR" in
    always) _ui_use_color=1 ;;
    never)  _ui_use_color=0 ;;
    auto)
      if [ -n "${NO_COLOR:-}" ]; then _ui_use_color=0
      elif ui_supports_color; then _ui_use_color=1
      else _ui_use_color=0; fi ;;
  esac

  if [ "$_ui_use_color" -eq 1 ]; then
    RST=$'\033[0m';  BOLD=$'\033[1m'; DIM=$'\033[2m'
    RED=$'\033[31m'; GRN=$'\033[32m'; YLW=$'\033[33m'
    BLU=$'\033[34m'; MAG=$'\033[35m'; CYN=$'\033[36m'; GRY=$'\033[90m'
  else
    RST=""; BOLD=""; DIM=""; RED=""; GRN=""; YLW=""; BLU=""; MAG=""; CYN=""; GRY=""
  fi
}

# Symbols (unicode; terminals in this project's target tiers handle them fine).
UI_OK="✓"; UI_ERR="✗"; UI_WARN="⚠"; UI_INFO="ℹ"; UI_STEP="▶"; UI_DOT="·"

hrule() {
  printf '%s────────────────────────────────────────────────────%s\n' "$GRY" "$RST"
}

banner() {
  local sub="${1:-}"
  printf '\n'
  printf '  %s%s✦ flosslicer%s  %s%s%s\n' "$BOLD" "$MAG" "$RST" "$GRY" "$sub" "$RST"
  printf '  %sa slicer for hand embroidery%s\n' "$DIM" "$RST"
  hrule
}

log_step() { printf '  %s%s%s %s\n' "$BLU" "$UI_STEP" "$RST" "$*"; }
log_ok()   { printf '  %s%s%s %s\n' "$GRN" "$UI_OK"   "$RST" "$*"; }
log_warn() { printf '  %s%s%s %s\n' "$YLW" "$UI_WARN" "$RST" "$*"; }
log_err()  { printf '  %s%s%s %s\n' "$RED" "$UI_ERR"  "$RST" "$*" 1>&2; }
log_info() { printf '  %s%s%s %s\n' "$CYN" "$UI_INFO" "$RST" "$*"; }
log_dim()  { printf '  %s%s %s%s\n' "$GRY" "$UI_DOT"  "$*"  "$RST"; }

# prefix_stream <name> <color> — read stdin, print colored "NAME│ line".
prefix_stream() {
  local name="$1" color="$2" label
  label="${BOLD}${color}${name}${RST}${GRY}│${RST}"
  local line
  while IFS= read -r line || [ -n "$line" ]; do
    printf '%s %s\n' "$label" "$line"
  done
}

# run_with_spinner <message> <cmd...> — spinner on a tty, plain otherwise.
# Command output is captured; shown only if the command fails.
run_with_spinner() {
  local msg="$1"; shift
  if [ "$_ui_use_color" -ne 1 ] || [ ! -t 1 ]; then
    log_step "$msg"
    "$@"
    return $?
  fi
  local logf frames idx rc f
  logf=$(mktemp 2>/dev/null || echo "/tmp/floss.$$.log")
  ( "$@" ) >"$logf" 2>&1 &
  local pid=$!
  frames='|/-\'
  idx=0
  while kill -0 "$pid" 2>/dev/null; do
    f=$(printf '%s' "$frames" | cut -c $(( idx % 4 + 1 )))
    printf '\r  %s%s%s %s' "$CYN" "$f" "$RST" "$msg"
    idx=$(( idx + 1 ))
    sleep 0.1
  done
  wait "$pid"; rc=$?
  if [ "$rc" -eq 0 ]; then
    printf '\r  %s%s%s %s\n' "$GRN" "$UI_OK" "$RST" "$msg"
  else
    printf '\r  %s%s%s %s\n' "$RED" "$UI_ERR" "$RST" "$msg"
    printf '%s' "$DIM"; tail -n 20 "$logf"; printf '%s' "$RST"
  fi
  rm -f "$logf"
  return $rc
}
