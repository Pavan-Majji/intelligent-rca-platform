$ErrorActionPreference = "Stop"
$demo = Join-Path $PSScriptRoot "opentelemetry-demo"
if (-not (Test-Path (Join-Path $demo "compose.yaml"))) {
    Write-Error "env/opentelemetry-demo not found. See env/README.md."
}
Push-Location $demo
try {
    docker compose -f compose.yaml -f compose.full.yaml -f compose.observability.yaml up --detach
    Write-Host "Demo is starting. Shop: http://localhost:8080"
    Write-Host "Jaeger: http://localhost:8080/jaeger/ui | Grafana: http://localhost:8080/grafana/ | Flags: http://localhost:8080/feature/"
} finally {
    Pop-Location
}
