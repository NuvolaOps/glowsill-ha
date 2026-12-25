"""Hassfest-style checks on manifest.json, hacs.json and the strings."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
COMP = ROOT / "custom_components" / "glowsill"


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def test_manifest() -> None:
    m = _load(COMP / "manifest.json")
    for key in ("domain", "name", "codeowners", "documentation", "issue_tracker",
                "version", "config_flow", "iot_class", "requirements"):
        assert key in m, key
    assert m["domain"] == "glowsill"
    assert m["iot_class"] == "local_polling"
    assert m["zeroconf"] == ["_glowsill._tcp.local."]
    assert re.fullmatch(r"\d+\.\d+\.\d+", m["version"])
    assert list(m) == sorted(m, key=lambda k: (k not in ("domain", "name"), k))
    assert _load(ROOT / "hacs.json")["name"]


def test_strings_match_translation_and_flow() -> None:
    strings = _load(COMP / "strings.json")
    assert strings == _load(COMP / "translations" / "en.json")
    source = (COMP / "config_flow.py").read_text()
    steps = set(re.findall(r"async def async_step_(\w+)", source)) - {"zeroconf", "reauth"}
    assert set(strings["config"]["step"]) == steps
    # every error / abort reason used in the flow has text
    used_errors = set(re.findall(r'return None, "(\w+)"', source))
    used_errors.add("cannot_connect")
    assert used_errors <= set(strings["config"]["error"])
    aborts = set(re.findall(r'reason="(\w+)"', source)) | {"already_configured", "reauth_successful"}
    assert aborts <= set(strings["config"]["abort"])
    assert "wrong_frame" in strings["config"]["abort"]


def test_entity_translation_keys_exist() -> None:
    strings = _load(COMP / "strings.json")["entity"]
    have = {(p, k) for p, v in strings.items() for k in v}
    for platform in ("button", "camera", "switch", "number", "select", "time", "sensor", "update"):
        src = (COMP / f"{platform}.py").read_text()
        for key in re.findall(r'translation_key="(\w+)"|GlowsillEntity.__init__\(self, coordinator, "(\w+)"|super\(\).__init__\(coordinator, "(\w+)"', src):
            for k in key:
                if k:
                    assert (platform, k) in have, (platform, k)
    # keys handed to helper constructors
    for pair in [("time", "night_starts"), ("time", "night_ends"), ("select", "photo_time"),
                 ("select", "clock"), ("select", "fit"), ("number", "brightness"),
                 ("update", "software"), ("camera", "screen")]:
        assert pair in have
