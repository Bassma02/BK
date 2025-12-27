"""
Endpoints for saving and retrieving programs.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.schemas.storage import (
    ProgramSaveRequest, ProgramResponse, ProgramListResponse
)
from app.storage import get_storage_backend
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/programs", response_model=ProgramResponse, status_code=201)
async def save_program(program: ProgramSaveRequest):
    """Save a generated program."""
    storage = get_storage_backend()
    
    try:
        program_data = program.model_dump()
        saved = await storage.save_program(program_data)
        return ProgramResponse(**saved)
    except Exception as e:
        logger.error(f"Error saving program: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error saving program: {str(e)}")


@router.get("/programs/{program_id}", response_model=ProgramResponse)
async def get_program(program_id: str):
    """Get a program by ID."""
    storage = get_storage_backend()
    
    program = await storage.get_program(program_id)
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    return ProgramResponse(**program)


@router.get("/programs", response_model=ProgramListResponse)
async def list_programs(
    profile_id: Optional[str] = Query(None, description="Filter by profile ID"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """List programs, optionally filtered by profile_id."""
    storage = get_storage_backend()
    
    programs = await storage.list_programs(profile_id=profile_id, limit=limit, offset=offset)
    total = len(programs)  # Approximate for in-memory
    
    return ProgramListResponse(
        total=total,
        limit=limit,
        offset=offset,
        programs=[ProgramResponse(**p) for p in programs]
    )

