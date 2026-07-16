#!/usr/bin/env bash
# Environment status dashboard — checks the toolchain and project setup.
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/lib/ui.sh"
. "$DIR/lib/common.sh"

COLOR_WHEN="auto"
case "${1:-}" in
  --color) COLOR_WHEN="always" ;;
  --color=*) COLOR_WHEN="${1#*=}" ;;
  --no-color) COLOR_WHEN="never" ;;
esac
ui_init "$COLOR_WHEN"

FAILED=0

# row <ok:0/1> <label> <detail>
row() {
  local ok="$1" label="$2" detail="$3" mark markcol detcol
  if [ "$ok" -eq 0 ]; then mark="$UI_OK"; markcol="$GRN"; detcol="$GRY"
  else mark="$UI_ERR"; markcol="$RED"; detcol="$YLW"; FAILED=$((FAILED + 1)); fi
  printf '  %s%s%s  %-20s %s%s%s\n' "$markcol" "$mark" "$RST" "$label" "$detcol" "$detail" "$RST"
}

check_cmd() { # <label> <cmd> <version-args...>
  local label="$1" cmd="$2"; shift 2
  if have "$cmd"; then
    row 0 "$label" "$("$cmd" "$@" 2>&1 | head -n1)"
  else
    row 1 "$label" "not found"
  fi
}

banner "doctor"

log_step "toolchain"
check_cmd "python3.12" python3.12 --version
check_cmd "python3" python3 --version
check_cmd "node" node --version
check_cmd "npm" npm --version
if have tmux; then row 0 "tmux (--tui)" "$(tmux -V)"; else row 1 "tmux (--tui)" "not found (optional)"; fi
if have git; then row 0 "git" "$(git --version)"; else row 1 "git" "not found (optional)"; fi

hrule
log_step "project"
if [ -x "$VENV_PY" ]; then row 0 "backend venv" "$("$VENV_PY" -V 2>&1)"; else row 1 "backend venv" "missing — run scripts/backend.sh"; fi
if [ -x "$VENV_PY" ] && "$VENV_PY" -c "import flosslicer" >/dev/null 2>&1; then
  row 0 "flosslicer pkg" "importable"
else
  row 1 "flosslicer pkg" "not installed — pip install -e backend[dev]"
fi
if [ -d "$FRONTEND_DIR/node_modules" ]; then row 0 "frontend deps" "node_modules present"; else row 1 "frontend deps" "missing — run scripts/frontend.sh"; fi
if [ -f "$BACKEND_DIR/src/flosslicer/palettes/dmc.json" ]; then row 0 "DMC catalog" "present"; else row 1 "DMC catalog" "missing"; fi

hrule
if [ "$FAILED" -eq 0 ]; then
  log_ok "all good — ${BOLD}scripts/dev.sh${RST} to start"
else
  log_warn "$FAILED item(s) need attention (optional items are fine to skip)"
fi
