$ErrorActionPreference = "Continue"

$backendDir = "C:\Users\pmajji.intern\OneDrive - Calibo Inc\Desktop\MajorProject\IRCA\intelligent-rca-platform\backend"
Set-Location $backendDir
& ".\.venv\Scripts\Activate.ps1"

$scenarios = @(
    @{ fault = "service_crash";    target = "cart" },
    @{ fault = "service_crash";    target = "checkout" },
    @{ fault = "service_crash";    target = "payment" },
    @{ fault = "db_cache_failure"; target = "valkey-cart" },
    @{ fault = "db_cache_failure"; target = "astronomy-db" },
    @{ fault = "api_timeout";      target = "payment" },
    @{ fault = "api_timeout";      target = "shipping" },
    @{ fault = "network_delay";    target = "cart" },
    @{ fault = "network_delay";    target = "recommendation" },
    @{ fault = "config_error";     target = "currency" },
    @{ fault = "config_error";     target = "product-catalog" },
    @{ fault = "bad_deployment";   target = "ad" },
    @{ fault = "bad_deployment";   target = "email" }
)

$startIndex = 1
$endIndex = 240

for ($i = $startIndex; $i -le $endIndex; $i++) {
    $runId = "R{0:D4}" -f $i
    $runDir = "C:\Users\pmajji.intern\OneDrive - Calibo Inc\Desktop\MajorProject\IRCA\intelligent-rca-platform\runs\$runId"
    $isDone = (Test-Path "..\runs\run_log.csv") -and (Select-String -Path "..\runs\run_log.csv" -Pattern "^$runId,.*,ok," -Quiet)
    if ($isDone) {
        Write-Host "[$((Get-Date).ToString('u'))] Skipping $runId (completed ok in run_log.csv)"
        continue
    }
    if (Test-Path $runDir) {
        Write-Host "[$((Get-Date).ToString('u'))] Cleaning incomplete folder $runDir before running $runId"
        Remove-Item -Recurse -Force $runDir
    }
    $scenario = $scenarios[($i - $startIndex) % $scenarios.Count]
    $fault = $scenario.fault
    $target = $scenario.target

    Write-Host "[$((Get-Date).ToString('u'))] Starting $runId | fault=$fault | target=$target"
    python -m app.runner.experiment_runner --run-id $runId --fault $fault --target $target --duration 300
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Run $runId exited with code $LASTEXITCODE. Stopping campaign so we can fix it."
        exit $LASTEXITCODE
    }
}

Write-Host "Campaign R0021-R0240 finished!"
