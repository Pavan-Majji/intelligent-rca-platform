$ErrorActionPreference = "Stop"
$demo = Join-Path $PSScriptRoot "opentelemetry-demo"
if (-not (Test-Path (Join-Path $demo "compose.yaml"))) {
    Write-Error "env/opentelemetry-demo not found. See env/README.md."
}
Push-Location $demo
try {
    docker compose -f compose.yaml -f compose.full.yaml -f compose.observability.yaml down --remove-orphans
} finally {
    Pop-Location
}
