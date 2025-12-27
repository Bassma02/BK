"""
Endpoints for saving and retrieving analyses.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.schemas.storage import (
    AnalysisSaveRequest, AnalysisResponse, AnalysisListResponse
)
from app.storage import get_storage_backend
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/analyses", response_model=AnalysisResponse, status_code=201)
async def save_analysis(analysis: AnalysisSaveRequest):
    """Save an analysis result."""
    storage = get_storage_backend()
    
    try:
        analysis_data = analysis.model_dump()
        saved = await storage.save_analysis(analysis_data)
        return AnalysisResponse(**saved)
    except Exception as e:
        logger.error(f"Error saving analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error saving analysis: {str(e)}")


@router.get("/analyses/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(analysis_id: str):
    """Get an analysis by ID."""
    storage = get_storage_backend()
    
    analysis = await storage.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return AnalysisResponse(**analysis)


@router.get("/analyses", response_model=AnalysisListResponse)
async def list_analyses(
    profile_id: Optional[str] = Query(None, description="Filter by profile ID"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """List analyses, optionally filtered by profile_id."""
    storage = get_storage_backend()
    
    analyses = await storage.list_analyses(profile_id=profile_id, limit=limit, offset=offset)
    total = len(analyses)  # Approximate for in-memory
    
    return AnalysisListResponse(
        total=total,
        limit=limit,
        offset=offset,
        analyses=[AnalysisResponse(**a) for a in analyses]
    )

