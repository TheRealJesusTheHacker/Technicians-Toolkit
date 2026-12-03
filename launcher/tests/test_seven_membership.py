"""The kit at seven: Sphinx removed, the rest pinned as they stand.

Sphinx joined the kit on 2026-10-21 and was bundled from bundle
1.1.0; the owner removed it by ruling (2026-11-19, confirmed
2026-11-20), and bundle 1.4.0 is the first bundle assembled without
it. (The eight-member era is pinned in the shipped bundles' own
manifests and in the changelog; this file replaces
test_sphinx_membership.py, which pinned that era against this same
pin file.) These tests pin the membership against the repo's real
pin file and against the window the assembler-built manifest
produces: seven bundled tools ready, the Beerus stick separate,
and no Sphinx anywhere in the pins.

The same change-set moves three member pins to their newest
versions of record — Argus v1.2.14, VectorZip v1.2.11, Aegis
v1.1.2 — per the standing sync rule (every member update updates
the Toolkit in the same change-set). Any change to EXPECTED_PINS
is a member sync of its own, never a side effect of membership
bookkeeping.
"""

import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from conftest import bundled_tool, write_bundle  # noqa: E402
from toolkit_launcher import __version__  # noqa: E402
from toolkit_launcher.app import build_window, run_check  # noqa: E402
from toolkit_launcher.discovery import discover  # noqa: E402
from toolkit_launcher.manifest import load_manifest  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_JSON = REPO_ROOT / "bundle" / "tools.json"

SEVEN = [
    bundled_tool(name="Argus", entrypoint="Argus.exe"),
    bundled_tool(name="NitroCore", entrypoint="NitroCoreOptimizer.exe"),
    bundled_tool(name="VectorZip", entrypoint="VectorZip.exe"),
    bundled_tool(name="Charon", entrypoint="Charon/Charon.exe"),
    bundled_tool(name="Lazarus", entrypoint="Lazarus.exe"),
    bundled_tool(name="Aegis", entrypoint="Aegis/Aegis.exe"),
    bundled_tool(name="Beerus", entrypoint="Beerus/Beerus.exe"),
]
STICK_ENTRY = {
    "name": "Beerus — Live Boot",
    "job": "Wipes drives completely, with proof it was done.",
    "note": "A bootable USB stick of its own — get it from the Beerus repo.",
}
ENTRYPOINTS = [t["entrypoint"] for t in SEVEN]

# The seven bundled pins of record. Bundle 1.4.0 assembled the
# previous Charon / Lazarus / Beerus pins; the 2026-11-30 pin sync
# moved those three, and these are the pins the next assembly
# builds from. The same day's owner correction then repointed
# Charon to the 2026-11-25 bug-hunt build (tag v1.0.6-bughunt,
# commit fc1da15): the fixes were found and made there, so that
# is the 1.0.6 the kit builds from; the October v1.0.6 tag
# (263b24b) stands as history. Bundle 1.5.0 then moved NitroCore
# to v1.1.7 and VectorZip to v1.2.12 under the owner's
# 2026-12-02 order to re-pin and ship.
EXPECTED_PINS = [
    ("Argus", "1.2.14", "v1.2.14", "ArgusPortable.zip"),
    ("NitroCore", "1.1.7", "v1.1.7", "NitroCorePortable.zip"),
    ("VectorZip", "1.2.12", "v1.2.12", "VectorZipPortable.zip"),
    ("Charon", "1.0.6", "v1.0.6-bughunt", "CharonPortable.zip"),
    ("Lazarus", "1.0.5", "v1.0.5", "LazarusPortable.zip"),
    ("Aegis", "1.1.2", "v1.1.2", "AegisPortable.zip"),
    ("Beerus", "0.6.4", "v0.6.4", "BeerusPortable.zip"),
]


@pytest.fixture(scope="module")
def qapp():
    yield QApplication.instance() or QApplication([])


def _tools_json():
    return json.loads(TOOLS_JSON.read_text(encoding="utf-8"))


def _membership_bundle(root):
    write_bundle(root, tools=SEVEN, linked=[STICK_ENTRY], absent=[])
    for rel in ENTRYPOINTS:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"fake tool")


def test_tools_json_seven_members_and_pins():
    config = _tools_json()
    # The seven bundled members' pins — Sphinx is not among them —
    # and the bundle they assemble as: 1.5.0 (1.4.0 was the first
    # without it).
    assert [
        (t["name"], t["version"], t["tag"], t["artifact"]) for t in config["tools"]
    ] == EXPECTED_PINS
    assert "Sphinx" not in [t["name"] for t in config["tools"]]
    assert config["bundle_version"] == "1.5.0"
    assert config["zip_name"] == "TechniciansToolkit-v1.5.0.zip"
    assert [e["name"] for e in config["linked"]] == ["Beerus — Live Boot"]
    # Nobody is absent: every member of the kit as it now stands is
    # in the bundle as files, so the honest shape is an empty list.
    assert config["absent"] == []


def test_tools_json_launcher_version_matches_the_launcher():
    # The manifest the assembler writes names the launcher version
    # from tools.json; the launcher names its own in __init__. They
    # move together or the shipped bundle would misreport itself.
    assert _tools_json()["launcher"]["version"] == __version__


def test_membership_states(qapp, tmp_path):
    _membership_bundle(tmp_path)
    manifest = load_manifest(tmp_path)
    assert [t.status for t in manifest.tools] == ["bundled"] * 7 + ["linked"]
    states = discover(tmp_path, manifest)
    by_name = {s.entry.name: s for s in states}
    for tool in SEVEN:
        assert by_name[tool["name"]].state == "ready", tool["name"]
    assert by_name["Beerus — Live Boot"].state == "separate"
    assert not any(s.state == "not_in_bundle" for s in states)
    assert "Sphinx" not in by_name


def test_membership_window_summary(qapp, tmp_path):
    _membership_bundle(tmp_path)
    window = build_window(tmp_path)
    cards = {c["entry"].name: c for c in window.tool_cards}
    assert set(cards) == {t["name"] for t in SEVEN} | {"Beerus — Live Boot"}
    for tool in SEVEN:
        card = cards[tool["name"]]
        assert card["button"].isEnabled(), tool["name"]
        assert card["button"].text() == "Launch", tool["name"]
        assert card["status"].text() == "Ready.", tool["name"]
    summary = window.findChild(QLabel, "SummaryLine")
    assert summary.text() == (
        "7 tools in this bundle  ·  1 on its own bootable stick"
    )
    window.close()


def test_membership_check_output(tmp_path, capsys):
    _membership_bundle(tmp_path)
    assert run_check(tmp_path) == 0
    out = capsys.readouterr().out
    assert "not_in_bundle" not in out
    assert "Beerus — Live Boot" in out and "separate" in out
