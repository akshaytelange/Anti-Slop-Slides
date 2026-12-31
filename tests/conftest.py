import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import pytest


@pytest.fixture(autouse=True)
def fixed_colour_codes(request, monkeypatch):
    """Most tests read a shape's colour back as a fixed code. Theme links are switched
    off for them and tested on their own (mark a test `theme_links` to keep them on)."""
    if "theme_links" not in request.keywords:
        import build_deck
        monkeypatch.setattr(build_deck, "LINK_THEME", False)


def pytest_configure(config):
    config.addinivalue_line("markers", "theme_links: build with colours linked to the PowerPoint theme")
