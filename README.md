# systems-monitoring

Monitoring for small live apps on one small server: security alerts (SSH,
sudo, new ports), uptime, host health, and availability SLOs with error
budgets. It watches [MCP-backbone](https://github.com/NabilRobert/MCP-backbone),
the [Pitstop](https://github.com/NabilRobert/pitstop-crew-public) demo and
[Framed](https://github.com/NabilRobert/author-website).
[agent-observability](https://github.com/NabilRobert/agent-observability)
answers "what happened in this request". This answers "is it working
right now, and who gets told when it isn't".

**No hand-written monitoring code:** it is configuration for tools that
already do each job, plus the tests that prove it.

```
 Vector (logs) ──────────────────────────────────────┐
                                                     ├─► Alertmanager (routes, groups)
 Vector (host metrics) ─┐                            │
                        ├─► VictoriaMetrics ─► vmalert (rules)
 blackbox (app probes) ─┘
```

**Result:** the whole always-on stack runs within **368 MB** of memory
caps. An app that stops is reported in under 4 minutes, and the rules are
covered by 94 unit tests and 32 end-to-end tests against the production
Compose file: every alert has an end-to-end test
([tests and measurements](docs/testing.md)).

## What it alerts on

Alertmanager sends every alert to Telegram. A **page** buzzes the phone; a
**ticket** arrives silently. Each message links its runbook.

| Area | Alerts | From |
|---|---|---|
| Security | SSH login, sudo command, sudo refusal, failed-login flood, new listening port | Vector, reading the auth log and the socket table |
| Apps | App down, prober not running, certificate expiring | blackbox probes |
| Host | Disk almost full or full, memory low, out-of-memory kill, monitoring pipeline silent | Vector's host metrics |
| SLOs | Fast burn, slow burn, budget trend | vmalert, over the probe results |
| Versions | Live version behind, unknown, check not running | Vector's version check against GitHub `main` |

The [runbook index](docs/runbooks/README.md) has every alert with its
severity.

## Run it

Needs Python 3.14 or later and [uv](https://docs.astral.sh/uv/); the
end-to-end tests also need Docker.

```bash
uv sync && uv run ruff check . && uv run pyright && uv run pytest
```

With Docker, the rules and the whole stack (about 12 minutes):
`uv run pytest -m e2e e2e/`.

## Layout

| Path | What |
|---|---|
| `deploy/` | The stack: Compose file, detection, probes, alert rules (each with unit tests) and message routing |
| `e2e/` | End-to-end tests in Docker |
| `tests/` | Quick checks that need no Docker |
| `docs/` | [How it works, step by step](docs/guide.md), [decisions](docs/adr/README.md), [planning](docs/planning/README.md), [a runbook per alert](docs/runbooks/README.md), [deploying](docs/runbook-deploy.md) |

## Licence

MIT.
