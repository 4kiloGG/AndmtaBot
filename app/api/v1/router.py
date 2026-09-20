"""Versioned API router."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()


@router.get("/status", tags=["status"])
async def status() -> dict[str, str]:
    return {"status": "ok"}


api_router = router
