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

## Run it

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
