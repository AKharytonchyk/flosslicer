#!/usr/bin/env bash
# Start just the backend (FastAPI · uvicorn).
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/lib/ui.sh"
. "$DIR/lib/common.sh"

COLOR_WHEN="auto"; RELOAD=1

usage() {
  cat <<EOF
${BOLD}flosslicer backend${RST}

${BOLD}Usage:${RST} scripts/backend.sh [options]
  --color[=WHEN] | --no-color   auto (default) | always | never
  --api-port N                  Port (default ${API_PORT})
  --no-reload                   Do not run uvicorn with --reload
  -h, --help
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --color) COLOR_WHEN="always" ;;
    --color=*) COLOR_WHEN="${1#*=}" ;;
    --no-color) COLOR_WHEN="never" ;;
    --api-port) shift; API_PORT="${1:?--api-port needs a value}" ;;
    --api-port=*) API_PORT="${1#*=}" ;;
    --no-reload) RELOAD=0 ;;
    -h|--help) ui_init "$COLOR_WHEN"; usage; exit 0 ;;
    *) ui_init "$COLOR_WHEN"; log_err "unknown option: $1"; usage; exit 2 ;;
  esac
  shift
done

ui_init "$COLOR_WHEN"
banner "backend"
ensure_backend_venv || exit 1
log_ok "starting uvicorn → ${BOLD}http://$API_HOST:$API_PORT${RST}  ${GRY}(Ctrl-C to stop)${RST}"
hrule
trap 'printf "\n"; log_ok "stopped."' INT TERM
run_backend "$RELOAD"
