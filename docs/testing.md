# Tests and measurements

What each group of tests proves, and what was measured while running them.
The commands are in the [README](../README.md#run-it).

| Check | What it proves |
|---|---|
| 61 rule tests (`vector test`) | Each security rule on real sshd, sudo (with or without a terminal) and `/proc/net/tcp` line shapes, and which containers' memory is kept: what alerts, at what severity and with what text; crafted user names can't plant a false address, and a command or folder that repeats sudo's field names is shown whole and flagged. The version check on behind, in date, API errors, version missing and unknown commit |
| 33 rule tests (`vmalert-tool unittest`) | Each uptime, host, SLO and version rule on made-up series over time (up to 3 days): when it fires, and when it must not, including right after a deploy or for a target just added |
| 79 mutations of the rules | 21 of the security rules, 19 of the metric rules, 37 of the version check (an error read as "in date", a page instead of a ticket, a shorter grace period) and 2 of the runbook links: each makes a test fail |
| 7 routing tests | `amtool` from the pinned image: the config is valid, and each kind of alert reaches the right receiver |
| 17 end-to-end tests, in Docker | The **production** compose file (images, hardening, caps, routing, health checks) with stand-ins for the message service and for an app: each security alert from a synthetic log line or socket table to a delivered message, within 60 s; host metrics, probe results and version checks reaching VictoriaMetrics; the app stopped → AppDown → restarted → Resolved; a login straight after log rotation; a login during an Alertmanager outage, delivered afterwards; no alert that no test caused |
| 10 quick tests | Every alert in both rule sets links a runbook that exists and is indexed; every relative link in the docs resolves; every example probe target has its own label and an https address |

## Measured

Locally (Docker Desktop, arm64), during the end-to-end run:

- **Memory:** every container stayed under its cap; the peaks are in
  [ADR-011](adr/0011-memory-budget.md), and VictoriaMetrics' separate
  30-day check is in [ADR-005](adr/0005-victoriametrics-host-metrics-from-vector.md).
- **Security alerts** arrived 15–23 s after their log line (Alertmanager's
  15 s grouping wait plus batching).
- **AppDown** arrived 3 min 56 s after the app stopped: 3 minutes is the
  rule's own wait, so one failed probe isn't an outage.

## The SLO alerts

They follow the multi-window burn-rate method of Google's SRE workbook,
scaled to 28 days ([ADR-008](adr/0008-juku-slos-and-error-budgets.md) has
the rates), with two additions found while testing: each needs most of its
window's probes first (or one failed probe right after a deploy would
page), and they stay quiet while `AppDown` already covers the outage.
