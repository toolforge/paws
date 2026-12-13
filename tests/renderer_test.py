"""Regression tests for renderer URL prefix handling."""

import importlib.util
from pathlib import Path
from unittest.mock import patch

import pytest
from werkzeug.test import Client
from werkzeug.wrappers import Response


@pytest.fixture
def renderer(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[1] / "images/renderer/renderer.py"
    spec = importlib.util.spec_from_file_location("renderer", source)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(
        "os.environ", {"BASE_PATH": str(tmp_path), "URL_PREFIX": "/public/"}
    ):
        spec.loader.exec_module(module)
    (tmp_path / "public.md").write_text("Prefix preserved", encoding="utf-8")
    (tmp_path / "other.md").write_text("Outside prefix", encoding="utf-8")
    # Isolate URL routing from the Linux-specific file descriptor checks.
    monkeypatch.setattr(
        module,
        "open_file",
        lambda path: (tmp_path / path).open(encoding="utf-8"),
    )
    return module


def test_removes_exact_prefix(renderer):
    response = Client(renderer.application, Response).get("/public/public.md")
    assert response.status_code == 200
    assert "Prefix preserved" in response.get_data(as_text=True)


def test_rejects_missing_prefix(renderer):
    response = Client(renderer.application, Response).get("/other.md")
    assert response.status_code == 404


def test_root_prefix(renderer):
    renderer.URL_PREFIX = "/"
    response = Client(renderer.application, Response).get("/public.md")
    assert response.status_code == 200
    assert "Prefix preserved" in response.get_data(as_text=True)
