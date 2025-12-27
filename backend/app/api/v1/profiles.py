"""
Endpoints for profile management.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.schemas.storage import (
    ProfileCreate, ProfileUpdate, ProfileResponse, ProfileListResponse
)
from app.storage import get_storage_backend
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/profiles", response_model=ProfileResponse, status_code=201)
async def create_profile(profile: ProfileCreate):
    """Create a new user profile."""
    storage = get_storage_backend()
    
    try:
        profile_data = profile.model_dump()
        created = await storage.create_profile(profile_data)
        return ProfileResponse(**created)
    except Exception as e:
        logger.error(f"Error creating profile: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error creating profile: {str(e)}")


@router.get("/profiles/{profile_id}", response_model=ProfileResponse)
async def get_profile(profile_id: str):
    """Get a profile by ID."""
    storage = get_storage_backend()
    
    profile = await storage.get_profile(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return ProfileResponse(**profile)


@router.put("/profiles/{profile_id}", response_model=ProfileResponse)
async def update_profile(profile_id: str, updates: ProfileUpdate):
    """Update a profile."""
    storage = get_storage_backend()
    
    # Remove None values
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    updated = await storage.update_profile(profile_id, update_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return ProfileResponse(**updated)


@router.get("/profiles", response_model=ProfileListResponse)
async def list_profiles(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """List profiles with pagination."""
    storage = get_storage_backend()
    
    profiles = await storage.list_profiles(limit=limit, offset=offset)
    total = len(profiles)  # In-memory: approximate. Firebase would need count query.
    
    return ProfileListResponse(
        total=total,
        limit=limit,
        offset=offset,
        profiles=[ProfileResponse(**p) for p in profiles]
    )

