#!/usr/bin/env bash
# Shared paths + ensure/run helpers. Source AFTER lib/ui.sh.

_common_this="${BASH_SOURCE[0]}"
LIB_DIR="$(cd "$(dirname "$_common_this")" && pwd)"
SCRIPTS_DIR="$(cd "$LIB_DIR/.." && pwd)"
ROOT_DIR="$(cd "$SCRIPTS_DIR/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/.venv"
VENV_PY="$VENV_DIR/bin/python3"

: "${API_HOST:=127.0.0.1}"
: "${API_PORT:=8000}"
: "${WEB_PORT:=5173}"
: "${PYTHON_BIN:=python3.12}"

have() { command -v "$1" >/dev/null 2>&1; }

# Ensure the backend virtualenv exists (creates + installs on first run).
ensure_backend_venv() {
  if [ -x "$VENV_PY" ]; then
    log_ok "backend venv present ($("$VENV_PY" -V 2>&1))"
    return 0
  fi
  if ! have "$PYTHON_BIN"; then
    if have python3; then PYTHON_BIN=python3; else
      log_err "no python3 found (need >=3.12)"; return 1
    fi
  fi
  log_step "creating backend venv with $PYTHON_BIN"
  run_with_spinner "create venv" "$PYTHON_BIN" -m venv "$VENV_DIR" || return 1
  run_with_spinner "upgrade pip" "$VENV_DIR/bin/python" -m pip install -q --upgrade pip || return 1
  run_with_spinner "install flosslicer[dev]" "$VENV_DIR/bin/pip" install -q -e "$BACKEND_DIR[dev]" || return 1
  log_ok "backend venv ready"
}

# Ensure frontend deps. $1=allow_install (1/0).
ensure_frontend_deps() {
  local allow_install="${1:-1}"
  if [ -d "$FRONTEND_DIR/node_modules" ]; then
    log_ok "frontend deps present"
    return 0
  fi
  if [ "$allow_install" != "1" ]; then
    log_warn "frontend node_modules missing — skipping install (run: npm install)"
    return 0
  fi
  if ! have npm; then log_err "npm not found (need Node 20+)"; return 1; fi
  run_with_spinner "npm install" bash -c "cd '$FRONTEND_DIR' && npm install --no-fund --no-audit" || return 1
  log_ok "frontend deps ready"
}

# Run the backend server. $1=reload (1/0). Execs uvicorn (foreground).
run_backend() {
  local reload="${1:-1}"
  if [ "$reload" = "1" ]; then
    ( cd "$BACKEND_DIR" && exec "$VENV_PY" -m uvicorn \
        flosslicer.api.app:app --host "$API_HOST" --port "$API_PORT" --reload )
  else
    ( cd "$BACKEND_DIR" && exec "$VENV_PY" -m uvicorn \
        flosslicer.api.app:app --host "$API_HOST" --port "$API_PORT" )
  fi
}

# Run the frontend dev server. Execs vite (foreground).
run_frontend() {
  ( cd "$FRONTEND_DIR" && exec npm run dev -- --port "$WEB_PORT" )
}

# Kill a process and all of its descendants.
kill_tree() {
  local p="$1" c
  for c in $(pgrep -P "$p" 2>/dev/null); do
    kill_tree "$c"
  done
  kill "$p" 2>/dev/null || true
}
