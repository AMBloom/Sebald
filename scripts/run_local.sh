#!/usr/bin/env bash
# Sebald 2.0 (V.F.D.) — Local Loopback Web Launcher (Ubuntu 24.04 LTS)
set -euo pipefail

LOOPBACK_HOST="127.0.0.1"
PORT="${PORT:-8765}"
HOST="$LOOPBACK_HOST"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
SEBALD_WEB="$REPO_ROOT/.venv/bin/sebald-web"

usage() {
  cat <<'EOF'
Usage: ./scripts/run_local.sh [--port PORT] [--host 127.0.0.1]

Start the Sebald 2.0 Dispatch Desk strictly on loopback (127.0.0.1).

Options:
  --port PORT   TCP port to bind on 127.0.0.1 (default: $PORT or 8765).
  --host HOST   Must be 127.0.0.1 (non-loopback hosts are rejected).
  -h, --help    Show this help message and exit.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --port)
      if [[ $# -lt 2 ]]; then
        echo "V.F.D. // CONFIGURATION ERROR: --port requires a value." >&2
        exit 2
      fi
      PORT="$2"
      shift 2
      ;;
    --port=*)
      PORT="${1#*=}"
      shift
      ;;
    --host)
      if [[ $# -lt 2 ]]; then
        echo "V.F.D. // CONFIGURATION ERROR: --host requires a value." >&2
        exit 2
      fi
      HOST="$2"
      shift 2
      ;;
    --host=*)
      HOST="${1#*=}"
      shift
      ;;
    *)
      echo "V.F.D. // CONFIGURATION ERROR: Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$HOST" != "$LOOPBACK_HOST" ]]; then
  echo "V.F.D. // CONFIGURATION ERROR: Refusing to bind to non-loopback host '$HOST'; only $LOOPBACK_HOST is permitted." >&2
  exit 2
fi

if [[ ! "$PORT" =~ ^[0-9]+$ ]] || (( 10#$PORT < 1 || 10#$PORT > 65535 )); then
  echo "V.F.D. // CONFIGURATION ERROR: Port must be an integer between 1 and 65535 (got '$PORT')." >&2
  exit 2
fi
PORT="$((10#$PORT))"

if [[ ! -x "$SEBALD_WEB" ]]; then
  cat >&2 <<'EOF'
V.F.D. // CONFIGURATION ERROR: .venv/bin/sebald-web not found or not executable.

Initialize the local virtual environment (Ubuntu 24.04 / PEP 668):
  /usr/bin/python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -e ".[dev]"
EOF
  exit 1
fi

echo "V.F.D. // Dispatch Desk: http://${LOOPBACK_HOST}:${PORT}"
exec "$SEBALD_WEB" --host "$LOOPBACK_HOST" --port "$PORT"
