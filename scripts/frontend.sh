#!/usr/bin/env bash
# Start just the frontend (Vite · React).
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/lib/ui.sh"
. "$DIR/lib/common.sh"

COLOR_WHEN="auto"; DO_INSTALL=1

usage() {
  cat <<EOF
${BOLD}flosslicer frontend${RST}

${BOLD}Usage:${RST} scripts/frontend.sh [options]
  --color[=WHEN] | --no-color   auto (default) | always | never
  --web-port N                  Port (default ${WEB_PORT})
  --no-install                  Do not auto-install missing deps
  -h, --help
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --color) COLOR_WHEN="always" ;;
    --color=*) COLOR_WHEN="${1#*=}" ;;
    --no-color) COLOR_WHEN="never" ;;
    --web-port) shift; WEB_PORT="${1:?--web-port needs a value}" ;;
    --web-port=*) WEB_PORT="${1#*=}" ;;
    --no-install) DO_INSTALL=0 ;;
    -h|--help) ui_init "$COLOR_WHEN"; usage; exit 0 ;;
    *) ui_init "$COLOR_WHEN"; log_err "unknown option: $1"; usage; exit 2 ;;
  esac
  shift
done

ui_init "$COLOR_WHEN"
banner "frontend"
ensure_frontend_deps "$DO_INSTALL" || exit 1
log_ok "starting Vite → ${BOLD}http://localhost:$WEB_PORT${RST}  ${GRY}(Ctrl-C to stop)${RST}"
hrule
trap 'printf "\n"; log_ok "stopped."' INT TERM
run_frontend
