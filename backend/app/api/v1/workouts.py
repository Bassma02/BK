"""
Endpoints for workout logs and statistics.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.schemas.storage import (
    WorkoutLogCreate, WorkoutLogResponse, WorkoutLogListResponse, WorkoutStatsResponse
)
from app.storage import get_storage_backend
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/workouts/logs", response_model=WorkoutLogResponse, status_code=201)
async def create_workout_log(log: WorkoutLogCreate):
    """Create a workout log entry."""
    storage = get_storage_backend()
    
    try:
        log_data = log.model_dump()
        created = await storage.save_workout_log(log_data)
        return WorkoutLogResponse(**created)
    except Exception as e:
        logger.error(f"Error creating workout log: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error creating workout log: {str(e)}")


@router.get("/workouts/logs", response_model=WorkoutLogListResponse)
async def list_workout_logs(
    profile_id: Optional[str] = Query(None, description="Filter by profile ID"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """List workout logs, optionally filtered by profile_id."""
    storage = get_storage_backend()
    
    logs = await storage.list_workout_logs(profile_id=profile_id, limit=limit, offset=offset)
    total = len(logs)  # Approximate for in-memory
    
    return WorkoutLogListResponse(
        total=total,
        limit=limit,
        offset=offset,
        logs=[WorkoutLogResponse(**l) for l in logs]
    )


@router.get("/workouts/logs/stats", response_model=WorkoutStatsResponse)
async def get_workout_stats(
    profile_id: str = Query(..., description="Profile ID")
):
    """Get workout statistics for a profile."""
    storage = get_storage_backend()
    
    stats = await storage.get_workout_stats(profile_id)
    return WorkoutStatsResponse(**stats)

