#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/opentelemetry-demo" 2>/dev/null || {
  echo "env/opentelemetry-demo not found. See env/README.md." >&2
  exit 1
}
# Add --volumes to also delete stored data (clean reset, like "make stop").
docker compose --env-file .env --env-file .env.override -f compose.yaml -f compose.full.yaml -f compose.observability.yaml down --remove-orphans
