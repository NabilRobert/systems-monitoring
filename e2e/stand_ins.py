"""Inputs for the alerts the CI runner can't be put into for real.

A full disk, low memory, a certificate about to expire, three days of a
failing app or a day of an out-of-date app can't be made on a runner in a
30-minute job. So, for those, the e2e test feeds VictoriaMetrics what the
real sources would report, and everything after that is production:
vmalert's rules, Alertmanager's routing and template, delivery. Each rule's
logic and timing on its own is proved by its unit test in
deploy/vmalert/tests/.

Two kinds of stand-in:
- current values, served by `stand-in-exporter` and scraped every 30 s like
  any target (`write_current_values`);
- history, imported with timestamps in the past (`slo_history`,
  `version_history`).
"""

import time

from e2e.stack import OUT, ROOT

# The scrape job of the stand-in exporter: its series carry job="stand-in".
STAND_IN_JOB = "stand-in"
SCRAPE_JOB = f"""
  # e2e only: stand-in values for conditions the runner can't be put in
  # (e2e/stand_ins.py). Their own labels (app, instance) are kept.
  - job_name: {STAND_IN_JOB}
    honor_labels: true
    static_configs:
      - targets: [stand-in-exporter:8080]
"""
# LiveVersionUnknown waits 6 hours, which a CI job can't; its unit test
# (deploy/vmalert/tests/version_test.yml) proves the 6 hours.
RULES_FOR_6H = "for: 6h"
RULES_FOR_E2E = "for: 0s"
DAY = 86400.0
PROBE_INTERVAL = 30.0
VERSION_CHECK_INTERVAL = 900.0


def write_e2e_scrape_config() -> None:
    """The production scrape config, plus the stand-in exporter's job."""
    production = (ROOT / "deploy" / "victoriametrics" / "scrape.yml").read_text()
    assert production.endswith("\n") and f"job_name: {STAND_IN_JOB}" not in production
    (OUT / "scrape.yml").write_text(production + SCRAPE_JOB)


def write_e2e_rules() -> None:
    """The production rules, with only LiveVersionUnknown's 6-hour wait cut."""
    production = (ROOT / "deploy" / "vmalert" / "rules.yml").read_text()
    assert production.count(RULES_FOR_6H) == 1
    (OUT / "rules.yml").write_text(production.replace(RULES_FOR_6H, RULES_FOR_E2E))


def write_current_values() -> None:
    """What the stand-in exporter serves for the whole run.

    - The root disk 97% full: DiskFull (over 95%) and DiskAlmostFull (85%).
    - Memory: the rule divides the largest `available` by the largest
      `total` across all series, so a total far above the runner's real one
      makes it about 1%: HostMemoryLow.
    - A certificate expiring in 2 days: CertificateExpiresVerySoon (under
      3 days) and CertificateExpiresSoon (14).
    """
    certificate = 'probe_ssl_earliest_cert_expiry{app="demo-cert",instance="https://cert.example/"}'
    lines = [
        'host_filesystem_used_ratio{mountpoint="/"} 0.97',
        "host_memory_available_bytes 1e9",
        "host_memory_total_bytes 1e12",
        f"{certificate} {time.time() + 2 * DAY:.0f}",
    ]
    folder = OUT / "stand-in"
    folder.mkdir()
    (folder / "metrics").write_text("\n".join(lines) + "\n")


def _series(name_and_labels: str, values: list[tuple[float, float]]) -> str:
    """Prometheus text format with timestamps (ms), as VictoriaMetrics imports."""
    return "".join(f"{name_and_labels} {value:g} {at * 1000:.0f}\n" for at, value in values)


def slo_history(now: float) -> str:
    """Three days of probes of `demo-burn`, every other one failing.

    An error ratio of 50% is over all three burn thresholds, and with one
    probe in two succeeding, AppDown (every probe failing) stays quiet, so
    it doesn't mute them.
    """
    probes = int(3 * DAY / PROBE_INTERVAL)
    values = [(now - n * PROBE_INTERVAL, float(n % 2)) for n in range(probes, -1, -1)]
    labels = 'probe_success{job="probe",app="demo-burn",instance="http://demo-burn/health"}'
    return _series(labels, values)


def version_history(now: float) -> str:
    """25 hours of checks of `demo-stale`, each 2 commits behind GitHub main."""
    checks = int(25 * 3600 / VERSION_CHECK_INTERVAL)
    values = [(now - n * VERSION_CHECK_INTERVAL, 2.0) for n in range(checks, -1, -1)]
    return _series('app_version_commits_behind{app="demo-stale"}', values)
