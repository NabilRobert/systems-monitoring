"""End to end: what must *not* have alerted. Runs after the other e2e files
(pytest orders them by name), so every caused alert has had time to arrive."""

import re
from pathlib import Path

import pytest

from e2e.stack import messages, text_of

pytestmark = pytest.mark.e2e


def test_old_lines_and_allowed_ports_never_alert(stack: Path):
    all_text = "\n".join(text_of(m) for m in messages())
    assert "oldsession" not in all_text
    # Ports as the alert writes them ("TCP port 0.0.0.0:8080"), never a bare
    # ":22": every message carries a clock time, and "14:22" contains it.
    assert "TCP port 0.0.0.0:22" not in all_text
    assert "127.0.0.1:5432" not in all_text


# The app each app alert is caused for (e2e/targets/apps.yml and
# e2e/stand_ins.py): the same alert for any other app is a false alarm, a
# burn page for the app the AppDown test stopped, for example.
CAUSED_FOR = {
    "AppDown": "demo-app",
    "AvailabilityFastBurn": "demo-burn",
    "AvailabilitySlowBurn": "demo-burn",
    "AvailabilityBudgetTrend": "demo-burn",
    "CertificateExpiresSoon": "demo-cert",
    "CertificateExpiresVerySoon": "demo-cert",
    "LiveVersionBehind": "demo-stale",
}


def headline_name(text: str) -> str:
    """The headline is "<status> · <b>Alert Name</b>": the name with spaces
    added between words, so they are taken out again here."""
    headline = re.search(r"· <b>(.+?)</b>", text)
    assert headline is not None, text
    return headline.group(1).replace(" ", "")


def test_nothing_else_alerted(stack: Path):
    """Only the alerts the tests cause: every rule's, and the delivery drill."""
    expected = {
        "SSHLogin", "SudoCommand", "SudoAuthFailure", "SSHFailedLoginFlood",
        "NewListeningPort", "DeliveryTest", "AppDown", "ProbesNotRunning",
        "CertificateExpiresSoon", "CertificateExpiresVerySoon", "DiskAlmostFull",
        "DiskFull", "HostMemoryLow", "OutOfMemoryKill", "MonitoringPipelineSilent",
        "LiveVersionBehind", "LiveVersionUnknown", "VersionCheckNotRunning",
        "AvailabilityFastBurn", "AvailabilitySlowBurn", "AvailabilityBudgetTrend",
    }  # fmt: skip
    names = {headline_name(text_of(message)) for message in messages()}
    assert names - expected == set()


def test_app_alerts_fired_only_for_the_app_that_caused_them(stack: Path):
    for message in messages():
        text = text_of(message)
        name = headline_name(text)
        # The context line names the app when the message is about one app.
        context = re.search(r"</b>\n<i>e2e-host · ([\w-]+)</i>", text)
        if name in CAUSED_FOR and context is not None:
            assert context.group(1) == CAUSED_FOR[name], text
