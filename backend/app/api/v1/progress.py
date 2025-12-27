"""
Endpoints for progress tracking.
"""
from fastapi import APIRouter, HTTPException, Query
from app.schemas.storage import (
    ProgressEntryCreate, ProgressEntryResponse, ProgressListResponse, ProgressStatsResponse
)
from app.storage import get_storage_backend
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/progress", response_model=ProgressEntryResponse, status_code=201)
async def create_progress_entry(entry: ProgressEntryCreate):
    """Create a progress entry."""
    storage = get_storage_backend()
    
    try:
        entry_data = entry.model_dump()
        created = await storage.save_progress_entry(entry_data)
        return ProgressEntryResponse(**created)
    except Exception as e:
        logger.error(f"Error creating progress entry: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error creating progress entry: {str(e)}")


@router.get("/progress/history", response_model=ProgressListResponse)
async def list_progress_entries(
    profile_id: str = Query(..., description="Profile ID"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """List progress entries for a profile."""
    storage = get_storage_backend()
    
    entries = await storage.list_progress_entries(profile_id=profile_id, limit=limit, offset=offset)
    total = len(entries)  # Approximate for in-memory
    
    return ProgressListResponse(
        total=total,
        limit=limit,
        offset=offset,
        entries=[ProgressEntryResponse(**e) for e in entries]
    )


@router.get("/progress/stats", response_model=ProgressStatsResponse)
async def get_progress_stats(
    profile_id: str = Query(..., description="Profile ID")
):
    """Get progress statistics for a profile."""
    storage = get_storage_backend()
    
    stats = await storage.get_progress_stats(profile_id)
    return ProgressStatsResponse(**stats)

