from __future__ import annotations

import importlib.util
from pathlib import Path


def test_initial_revision_importable() -> None:
    revision_path = Path(__file__).resolve().parents[2] / "alembic" / "versions" / "0001_initial_schema.py"
    spec = importlib.util.spec_from_file_location("initial_schema", revision_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert getattr(module, "revision", None) == "0001_initial_schema"
