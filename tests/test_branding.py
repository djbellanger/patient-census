"""Tests for the hospital look (story 6.5)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import branding  # noqa: E402
import onboarding  # noqa: E402


def test_a_typed_name_cant_add_html():
    page = branding.banner("Hi", "text", name="<script>x</script> Ruiz")
    assert "<script>" not in page


@pytest.mark.parametrize("name, expected", [("Ana Maria Ruiz", "AR"), ("Cher", "C"), ("!!", "?")])
def test_initials(name, expected):
    assert branding.initials(name) == expected


def test_only_requester_days_become_tickets():
    days = onboarding.days()
    assert [d["day"] for d in days if branding.ticket(d["goal"], False)] == [2, 7]
    assert "Resolved" in branding.ticket(days[1]["goal"], True)


def test_logo_files_exist():
    assert branding.LOGO.exists() and branding.MARK.exists()
