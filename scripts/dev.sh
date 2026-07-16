#!/usr/bin/env bash
# flosslicer dev — run the backend (FastAPI) and frontend (Vite) together with
# pretty, colored, prefixed logs. Supports --color and --tui.
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/lib/ui.sh"
. "$DIR/lib/common.sh"

COLOR_WHEN="auto"; USE_TUI=0; DO_INSTALL=1; RELOAD=1; RUN_BE=1; RUN_FE=1; OPEN=0
PIDS=""

usage() {
  cat <<EOF
${BOLD}flosslicer dev${RST} — aggregate backend + frontend

${BOLD}Usage:${RST} scripts/dev.sh [options]

${BOLD}Options:${RST}
  --tui               Split-pane view via tmux (falls back to interleaved logs)
  --color[=WHEN]      Colorize output: auto (default) | always | never
  --no-color          Disable color (same as --color=never)
  --backend-only      Run only the backend (API)
  --frontend-only     Run only the frontend (UI)
  --api-port N        Backend port (default ${API_PORT})
  --web-port N        Frontend port (default ${WEB_PORT})
  --no-install        Do not auto-install missing frontend deps
  --no-reload         Do not run uvicorn with --reload
  --open              Open the UI in a browser once it is up
  -h, --help          Show this help

${BOLD}Examples:${RST}
  scripts/dev.sh                      # both servers, colored interleaved logs
  scripts/dev.sh --tui                # tmux split: backend on top, frontend below
  scripts/dev.sh --color=always --open
  scripts/dev.sh --backend-only --api-port 8080
EOF
}

cleanup() {
  trap - INT TERM EXIT
  printf '\n'
  log_step "shutting down…"
  for p in $PIDS; do kill_tree "$p"; done
  wait 2>/dev/null || true
  log_ok "stopped. bye 👋"
}

open_browser() {
  if have curl; then
    curl -s --retry 60 --retry-delay 1 --retry-connrefused \
      "http://127.0.0.1:$WEB_PORT" >/dev/null 2>&1 || true
  fi
  if have open; then open "http://localhost:$WEB_PORT"
  elif have xdg-open; then xdg-open "http://localhost:$WEB_PORT"; fi
}

run_interleaved() {
  trap cleanup INT TERM EXIT
  if [ "$RUN_BE" -eq 1 ]; then
    run_backend "$RELOAD" > >(prefix_stream "BE" "$BLU") 2>&1 &
    PIDS="$PIDS $!"
  fi
  if [ "$RUN_FE" -eq 1 ]; then
    run_frontend > >(prefix_stream "FE" "$MAG") 2>&1 &
    PIDS="$PIDS $!"
  fi
  [ "$OPEN" -eq 1 ] && open_browser &
  log_ok "running — press ${BOLD}Ctrl-C${RST} to stop"
  hrule
  wait
}

run_tui() {
  local sess="flosslicer"
  tmux has-session -t "$sess" 2>/dev/null && tmux kill-session -t "$sess"

  local reload_flag=""; [ "$RELOAD" = "1" ] && reload_flag="--reload"
  local be_cmd fe_cmd
  be_cmd="cd '$BACKEND_DIR' && '$VENV_PY' -m uvicorn flosslicer.api.app:app --host $API_HOST --port $API_PORT $reload_flag"
  fe_cmd="cd '$FRONTEND_DIR' && npm run dev -- --port $WEB_PORT"

  if [ "$RUN_BE" -eq 1 ] && [ "$RUN_FE" -eq 1 ]; then
    tmux new-session -d -s "$sess" -n dev "$be_cmd"
    tmux split-window -v -t "$sess:dev" "$fe_cmd"
    tmux select-layout -t "$sess:dev" even-vertical >/dev/null
  elif [ "$RUN_BE" -eq 1 ]; then
    tmux new-session -d -s "$sess" -n dev "$be_cmd"
  else
    tmux new-session -d -s "$sess" -n dev "$fe_cmd"
  fi

  tmux set-option -t "$sess" mouse on >/dev/null 2>&1
  tmux set-option -t "$sess" status-style "bg=colour53,fg=white" >/dev/null 2>&1
  tmux set-option -t "$sess" status-left "  ✦ flosslicer dev   " >/dev/null 2>&1
  tmux set-option -t "$sess" status-right " BE :$API_PORT  •  FE :$WEB_PORT  " >/dev/null 2>&1
  tmux set-option -t "$sess" status-left-length 40 >/dev/null 2>&1

  log_ok "tmux session '${BOLD}$sess${RST}' — Ctrl-b then d to detach"
  log_dim "kill later with: tmux kill-session -t $sess"
  hrule
  tmux attach -t "$sess"
}

# ---- parse args ----
while [ $# -gt 0 ]; do
  case "$1" in
    --tui) USE_TUI=1 ;;
    --color) COLOR_WHEN="always" ;;
    --color=*) COLOR_WHEN="${1#*=}" ;;
    --no-color) COLOR_WHEN="never" ;;
    --backend-only) RUN_FE=0 ;;
    --frontend-only) RUN_BE=0 ;;
    --api-port) shift; API_PORT="${1:?--api-port needs a value}" ;;
    --api-port=*) API_PORT="${1#*=}" ;;
    --web-port) shift; WEB_PORT="${1:?--web-port needs a value}" ;;
    --web-port=*) WEB_PORT="${1#*=}" ;;
    --no-install) DO_INSTALL=0 ;;
    --no-reload) RELOAD=0 ;;
    --open) OPEN=1 ;;
    -h|--help) ui_init "$COLOR_WHEN"; usage; exit 0 ;;
    *) ui_init "$COLOR_WHEN"; log_err "unknown option: $1"; usage; exit 2 ;;
  esac
  shift
done

ui_init "$COLOR_WHEN"
banner "dev"
[ "$RUN_BE" -eq 1 ] && log_info "backend  → ${BOLD}http://$API_HOST:$API_PORT${RST} ${GRY}(FastAPI · uvicorn)${RST}"
[ "$RUN_FE" -eq 1 ] && log_info "frontend → ${BOLD}http://localhost:$WEB_PORT${RST} ${GRY}(Vite · React)${RST}"
if [ "$USE_TUI" -eq 1 ]; then log_info "mode: ${BOLD}tmux split${RST}"; else log_info "mode: interleaved logs"; fi
hrule

[ "$RUN_BE" -eq 1 ] && { ensure_backend_venv || exit 1; }
[ "$RUN_FE" -eq 1 ] && { ensure_frontend_deps "$DO_INSTALL" || exit 1; }
hrule

if [ "$USE_TUI" -eq 1 ]; then
  if have tmux; then
    run_tui
    exit $?
  fi
  log_warn "tmux not found — falling back to interleaved logs (install tmux for --tui)"
fi
run_interleaved
