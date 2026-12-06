#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${1:-8420}"
URL="http://127.0.0.1:${PORT}/PlayablePrototype/"
echo "Starting offline Myanmar Childhood World server at ${URL}"
echo "Press Ctrl+C to stop."
if command -v open >/dev/null 2>&1; then
  (sleep 1 && open "${URL}") &
fi
exec python3 -m http.server "${PORT}" --bind 127.0.0.1 --directory "${ROOT_DIR}"
