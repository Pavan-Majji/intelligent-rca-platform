# env/ : OpenTelemetry Demo (target system)

The OpenTelemetry Astronomy Shop is the system we break on purpose. **Use it as-is. Do not edit its files.**

## Add the demo (once per member)

1. Extract `opentelemetry-demo-main.zip` here and rename the folder so this file exists:
   ```
   env/opentelemetry-demo/compose.yaml
   ```
2. Or clone it instead (same result):
   ```bash
   git clone https://github.com/open-telemetry/opentelemetry-demo.git env/opentelemetry-demo
   ```

`env/opentelemetry-demo/` is in `.gitignore`, so it is not pushed to our repository. Keep the same demo version for everyone (the zip is version 3.1.0).

## Start and stop

```bash
./env/start-demo.sh        # Linux / Mac / WSL
./env/stop-demo.sh
```
```powershell
.\env\start-demo.ps1       # Windows PowerShell
.\env\stop-demo.ps1
```

Plain `docker compose up` starts only the core shop (no Jaeger, Prometheus, Kafka). The scripts use the full set of files that this project needs. The first start downloads several GB of images, so use a good connection.

## Addresses

| What | URL |
|---|---|
| Web store | http://localhost:8080 |
| Jaeger (traces) | http://localhost:8080/jaeger/ui |
| Grafana (dashboards) | http://localhost:8080/grafana/ |
| Load generator | http://localhost:8080/loadgen/ |
| Failure flags (flagd UI) | http://localhost:8080/feature/ |

## Notes

- Needs about 8 GB RAM for containers. On Windows set `memory=12GB` in `.wslconfig`.
- Only run on trusted networks. The demo publishes the Envoy admin port and Prometheus on all interfaces and runs OpenSearch without security.
- Keep the demo's `LICENSE` (Apache-2.0).
