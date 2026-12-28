"""Read-only dashboard backend for the Next New Thing Watch Space.

Mounted by the dashboard host at /api/plugins/next-new-thing/.
Standalone testable: only fastapi and the standard library are used.
Data comes from the local SQLite database; no external calls.
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter

router = APIRouter()


def _get_data():
    """Delegate to the main package so seeding and schema work."""
    import sys
    from pathlib import Path

    pkg_dir = Path(__file__).resolve().parent.parent
    if str(pkg_dir) not in sys.path:
        sys.path.insert(0, str(pkg_dir))
    from __init__ import get_dashboard_data  # noqa: E402, F401
    return get_dashboard_data()


@router.get("/health")
def health() -> dict[str, Any]:
    data = _get_data()
    return {
        "ok": True,
        "health": data["health"],
        "counts": data["counts"],
    }


@router.get("/summary")
def summary() -> dict[str, Any]:
    data = _get_data()
    return {
        "ok": True,
        "readonly": True,
        "data": data,
    }


@router.get("/items/checklist")
def checklist_items() -> dict[str, Any]:
    data = _get_data()
    return {"ok": True, "items": data["checklist"]}


@router.get("/items/ideas")
def ideas_items() -> dict[str, Any]:
    data = _get_data()
    return {"ok": True, "items": data["ideas"]}


@router.get("/items/repositories")
def repos_items() -> dict[str, Any]:
    data = _get_data()
    return {"ok": True, "items": data["repositories"]}


@router.get("/items/videos")
def videos_items() -> dict[str, Any]:
    data = _get_data()
    return {"ok": True, "items": data["videos"]}
