"""One version number: the package, the change log, the bundles and the website say the same."""
import json
import re

import pytest

from design_os_brand import __version__
from shipped import ROOT


def test_the_package_and_the_change_log_say_the_same():
    assert re.search(r'^version = "(.+)"$', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1] == __version__
    numbers = re.findall(r"^## (\d+\.\d+\.\d+), \d{4}-\d\d-\d\d$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert numbers[0] == __version__


@pytest.mark.parametrize("file", ["claude-code/.claude-plugin/plugin.json", "gemini/gemini-extension.json", "codex/plugin.json", "grok-build/plugin.json"])
def test_a_bundle_carries_the_version(file):
    assert json.loads((ROOT / "bundles" / file).read_text(encoding="utf-8"))["version"] == __version__


@pytest.mark.parametrize("page", ["index.html", "vi/index.html"])
def test_the_website_links_to_this_release_only(page):
    text = (ROOT / "docs" / page).read_text(encoding="utf-8")
    assert set(re.findall(r"releases/tag/v([\d.]+\d)", text)) == {__version__} and f'"version":"{__version__}"' in text
