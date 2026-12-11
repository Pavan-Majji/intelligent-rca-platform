# Same as the demo's own "make start" (core + full + observability).
$ErrorActionPreference = "Stop"
$demo = Join-Path $PSScriptRoot "opentelemetry-demo"
if (-not (Test-Path (Join-Path $demo "compose.yaml"))) {
    Write-Error "env/opentelemetry-demo not found. See env/README.md."
}
Push-Location $demo
try {
    docker compose --env-file .env --env-file .env.override -f compose.yaml -f compose.full.yaml -f compose.observability.yaml up --force-recreate --remove-orphans --detach
    Write-Host ""
    Write-Host "Demo is starting (first start downloads images; wait 2-5 minutes)."
    Write-Host "Shop: http://localhost:8080 | Jaeger: http://localhost:8080/jaeger/ui | Grafana: http://localhost:8080/grafana/"
    Write-Host "Load generator: http://localhost:8080/loadgen/ | Flags: http://localhost:8080/feature/"
    Write-Host "Then check the connection:  cd backend; python -m app.telemetry.doctor"
} finally {
    Pop-Location
}
