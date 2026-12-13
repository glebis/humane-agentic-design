"""Regression controls exercise decisions without a browser dependency."""
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "art_direction" / "check.py"
spec = importlib.util.spec_from_file_location("art_direction_check", path)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def state(spread=0):
    button = dict(bg="rgb(34, 34, 34)", fg=probe.WHITE, spread=spread,
                  weight="400", uncertain=False)
    return dict(active=button, invited=dict(button, weight="700"), button=button,
                rows=2, fits=True, colored=bool(spread), uncertain=False)


def test_open_brief_neutral_is_observation():
    report = probe.assess("main", [state(), state()])
    assert report["status_difference"] and not report["primary_chroma"]
    assert report["failures"] == []
    assert probe.assess("main", [state(24)])["primary_chroma"]
    assert not probe.assess("main", [state(23)])["primary_chroma"]


def test_late_colour_leak_or_ambiguous_surface():
    assert not probe.assess("mono", [state(), state()])["failures"]
    assert probe.assess("mono", [state(), state(1)])["failures"]
    ambiguous = dict(state(), uncertain=True)
    assert probe.assess("mono", [ambiguous])["failures"] == ["monochrome unverified"]


def test_lock_survives_focus():
    purple = state(131)
    purple["button"] = dict(purple["button"], bg=probe.LOCK)
    assert not probe.assess("locked", [purple, purple])["failures"]
    assert probe.assess("locked", [purple, state()])["failures"] == ["locked colour at focus"]


def test_viewport_failures_are_independent():
    report = probe.assess("main", [dict(state(), rows=0), dict(state(), fits=False)])
    assert report["failures"] == ["no complete first row", "horizontal overflow"]
