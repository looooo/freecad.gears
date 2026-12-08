"""Shared fixtures for FreeCAD workbench tests (headless)."""

import os
import sys

import pytest

from freecad import app


def pytest_sessionfinish(session, exitstatus):
    """After visual tests, bypass interpreter teardown.

    A static destructor in libFreeCADGui calls PyGILState_Ensure after the
    Python interpreter is finalized, which segfaults at process exit. The
    visual tests open a GUI session, so end the process with os._exit once
    pytest is done. The exit status is persisted in .pytest_exitstatus for
    wrapper scripts (scripts/run_visual_tests_xvfb.py).
    """
    visual = any(
        getattr(getattr(item, "module", None), "__name__", "") == "test_visual_projects"
        for item in session.items
    )
    if not visual:
        return
    try:
        from pathlib import Path

        status_file = Path(__file__).resolve().parents[1] / ".pytest_exitstatus"
        status_file.write_text(str(int(exitstatus)))
    except Exception:
        pass
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(int(exitstatus))


@pytest.fixture
def doc(request):
    """Temporary FreeCAD document, closed after the test."""
    raw = "wb_" + request.node.name
    name = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in raw)[:50]
    document = app.newDocument(name)
    try:
        yield document
    finally:
        try:
            app.closeDocument(document.Name)
        except Exception:
            pass


@pytest.fixture
def headless_viewprovider():
    """Allow GearConnector ViewProviders to construct without a GUI ViewObject."""
    from freecad.gears.connector import ViewProviderGearConnector

    original = ViewProviderGearConnector.__init__

    def _init(self, vobj, icon_fn=None):
        if vobj is None:
            self.icon_fn = icon_fn or ""
            return None
        return original(self, vobj, icon_fn)

    ViewProviderGearConnector.__init__ = _init
    try:
        yield
    finally:
        ViewProviderGearConnector.__init__ = original
