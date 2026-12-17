"""End to end: the alerts about monitoring itself. Vector and the prober are
stopped together, so their 5-minute waits overlap, then started again.
Needs Docker; takes about 10 minutes.

Vector being down also stops the version check. Its alert needs an hour
without results; the results already stored are deleted to stand in for
that hour, which a CI job can't wait.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest

from e2e.stack import check_delivery, compose, delete_series, wait_for

pytestmark = pytest.mark.e2e

VERSION_RESULTS = '{__name__=~"app_version_commits_behind|app_version_check_unknown"}'
# 5 minutes of silence, plus each rule's own wait and evaluation interval.
STOPPED_WAIT = 8 * 60.0
# Its group is evaluated every 5 minutes and it waits 5 minutes: up to 10.
VERSION_CHECK_WAIT = 12 * 60.0


@pytest.fixture(scope="module")
def vector_and_prober_stopped(stack: Path) -> Iterator[None]:
    compose("stop", "vector", "blackbox")
    try:
        delete_series(VERSION_RESULTS)
        yield
    finally:
        compose("start", "vector", "blackbox")


def test_a_stopped_prober_pages(vector_and_prober_stopped: None):
    message = wait_for("🔴 <b>PAGE</b> · <b>Probes Not Running</b>", timeout=STOPPED_WAIT)
    check_delivery(message, silent=False)


def test_a_stopped_vector_pages(vector_and_prober_stopped: None):
    message = wait_for("🔴 <b>PAGE</b> · <b>Monitoring Pipeline Silent</b>", timeout=STOPPED_WAIT)
    check_delivery(message, silent=False)


def test_an_hour_without_version_checks_is_a_silent_ticket(vector_and_prober_stopped: None):
    headline = "🟡 <b>TICKET</b> · <b>Version Check Not Running</b>"
    message = wait_for(headline, timeout=VERSION_CHECK_WAIT)
    check_delivery(message, silent=True)
