# Failure flags mapped to fault types (Teja, Week 1)

Source: `env/opentelemetry-demo/src/flagd/demo.flagd.json`. Toggle flags at http://localhost:8080/feature/.

Fault types: service crash, DB/cache failure, network delay, API timeout, configuration error, bad deployment.

| Flag | What it does | Fault type it covers | Needs another method? |
|---|---|---|---|
| | | | |

## Fault types with no matching flag
| Fault type | Planned method (docker CLI, tc netem, Toxiproxy, ...) |
|---|---|
| | |
