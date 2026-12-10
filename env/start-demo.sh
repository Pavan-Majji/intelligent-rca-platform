#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/opentelemetry-demo" 2>/dev/null || {
  echo "env/opentelemetry-demo not found. See env/README.md." >&2
  exit 1
}
docker compose -f compose.yaml -f compose.full.yaml -f compose.observability.yaml up --detach
echo "Demo is starting. Shop: http://localhost:8080"
echo "Jaeger: http://localhost:8080/jaeger/ui | Grafana: http://localhost:8080/grafana/ | Flags: http://localhost:8080/feature/"
