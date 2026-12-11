#!/usr/bin/env bash
# Same as the demo's own "make start" (core + full + observability).
set -euo pipefail
cd "$(dirname "$0")/opentelemetry-demo" 2>/dev/null || {
  echo "env/opentelemetry-demo not found. See env/README.md." >&2
  exit 1
}
docker compose --env-file .env --env-file .env.override -f compose.yaml -f compose.full.yaml -f compose.observability.yaml up --force-recreate --remove-orphans --detach
echo
echo "Demo is starting (first start downloads images; wait 2-5 minutes)."
echo "Shop: http://localhost:8080 | Jaeger: http://localhost:8080/jaeger/ui | Grafana: http://localhost:8080/grafana/"
echo "Load generator: http://localhost:8080/loadgen/ | Flags: http://localhost:8080/feature/"
echo "Then check the connection:  cd backend && python -m app.telemetry.doctor"
