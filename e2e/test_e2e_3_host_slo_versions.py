"""End to end: the host, certificate, SLO and version alerts, from VictoriaMetrics
through the production rules and routing to the Telegram stand-in. Needs Docker.

The out-of-memory kill is real. The other inputs are stand-ins, set up as the
stack starts (e2e/stand_ins.py says what and why), so these alerts have fired
by the time this file runs, except DiskAlmostFull, which waits 15 minutes.
"""

import re
import subprocess
from pathlib import Path

import pytest

from e2e.stack import ROOT, check_delivery, text_of, wait_for

pytestmark = pytest.mark.e2e

_python_image = re.search(
    r"image: (python:\S+)", (ROOT / "e2e" / "compose.override.yaml").read_text()
)
assert _python_image is not None
PYTHON_IMAGE = _python_image.group(1)
# The stand-in values are served from the start: 15 minutes of the full disk
# plus scrape and evaluation, counted from whenever this test starts.
DISK_ALMOST_FULL_WAIT = 20 * 60.0


def test_disk_full_pages(stack: Path):
    message = wait_for("🔴 <b>PAGE</b> · <b>Disk Full</b>\n<i>e2e-host</i>", timeout=600)
    check_delivery(message, silent=False)
    assert "The root disk is 97% full: writes will start failing" in text_of(message)


def test_disk_almost_full_is_a_silent_ticket(stack: Path):
    headline = "🟡 <b>TICKET</b> · <b>Disk Almost Full</b>\n<i>e2e-host</i>"
    message = wait_for(headline, timeout=DISK_ALMOST_FULL_WAIT)
    check_delivery(message, silent=True)
    assert "The root disk is 97% full" in text_of(message)


def test_host_memory_low_pages(stack: Path):
    message = wait_for("🔴 <b>PAGE</b> · <b>Host Memory Low</b>", timeout=600)
    check_delivery(message, silent=False)
    assert "memory is available" in text_of(message)


def test_a_container_killed_for_lack_of_memory_pages(stack: Path):
    """A real kill: a container allocating far past its memory cap."""
    # Filled, not just reserved: untouched zero pages wouldn't count.
    allocate = ["python", "-c", "b'x' * (512 * 2**20)"]
    capped = ["--memory=32m", "--memory-swap=32m"]
    killed = subprocess.run(
        ["docker", "run", "--rm", *capped, PYTHON_IMAGE, *allocate],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert killed.returncode == 137, f"not killed by the kernel: {killed.stderr}"
    message = wait_for("🔴 <b>PAGE</b> · <b>Out Of Memory Kill</b>", timeout=180)
    check_delivery(message, silent=False)


def test_certificate_expiring_in_days_pages(stack: Path):
    headline = "🔴 <b>PAGE</b> · <b>Certificate Expires Very Soon</b>\n<i>e2e-host · demo-cert</i>"
    message = wait_for(headline, timeout=300)
    check_delivery(message, silent=False)
    assert "The certificate for https://cert.example/ expires in 2.0 days" in text_of(message)


def test_certificate_expiring_in_weeks_is_a_silent_ticket(stack: Path):
    headline = "🟡 <b>TICKET</b> · <b>Certificate Expires Soon</b>\n<i>e2e-host · demo-cert</i>"
    message = wait_for(headline, timeout=300)
    check_delivery(message, silent=True)
    assert "The certificate for https://cert.example/ expires in 2 days" in text_of(message)


def test_fast_budget_burn_pages(stack: Path):
    headline = "🔴 <b>PAGE</b> · <b>Availability Fast Burn</b>\n<i>e2e-host · demo-burn</i>"
    message = wait_for(headline, timeout=300)
    check_delivery(message, silent=False)
    assert "demo-burn is spending its availability budget fast" in text_of(message)


def test_slow_budget_burn_pages(stack: Path):
    headline = "🔴 <b>PAGE</b> · <b>Availability Slow Burn</b>\n<i>e2e-host · demo-burn</i>"
    message = wait_for(headline, timeout=300)
    check_delivery(message, silent=False)
    assert "5% of the month" in text_of(message)


def test_budget_trend_is_a_silent_ticket(stack: Path):
    headline = "🟡 <b>TICKET</b> · <b>Availability Budget Trend</b>\n<i>e2e-host · demo-burn</i>"
    message = wait_for(headline, timeout=300)
    check_delivery(message, silent=True)
    assert "demo-burn is on course to spend its whole availability budget" in text_of(message)


def test_an_app_a_day_behind_main_is_a_silent_ticket(stack: Path):
    headline = "🟡 <b>TICKET</b> · <b>Live Version Behind</b>\n<i>e2e-host · demo-stale</i>"
    # The version rules are evaluated every 5 minutes.
    message = wait_for(headline, timeout=600)
    check_delivery(message, silent=True)
    assert "by at least 2 commits: it needs a deploy" in text_of(message)


def test_an_app_whose_version_cant_be_read_is_a_silent_ticket(stack: Path):
    """From the real version check of demo-no-version; only the 6-hour wait is cut."""
    message = wait_for("which version demo-no-version is running (version_missing)", timeout=600)
    assert text_of(message).startswith("🟡 <b>TICKET</b> · <b>Live Version Unknown</b>")
    check_delivery(message, silent=True)
