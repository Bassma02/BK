"""
Schemas for storage-related requests and responses.
"""
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime


# ===== PROFILES =====
class ProfileCreate(BaseModel):
    """Request to create a profile"""
    sex: Literal["male", "female"]
    age: int = Field(..., ge=13, le=100)
    height_cm: float = Field(..., gt=0)
    weight_kg: float = Field(..., gt=0)
    fitness_level: Literal["beginner", "intermediate", "advanced"]
    main_goal: Literal["fat_loss", "muscle_gain", "health", "return_to_sport"]
    injuries: List[str] = Field(default_factory=list)
    availability: Dict[str, int] = Field(..., description="sessions_per_week and minutes_per_session")
    equipment_available: Literal["none", "bodyweight", "dumbbells", "gym"]


class ProfileUpdate(BaseModel):
    """Request to update a profile"""
    age: Optional[int] = Field(None, ge=13, le=100)
    height_cm: Optional[float] = Field(None, gt=0)
    weight_kg: Optional[float] = Field(None, gt=0)
    fitness_level: Optional[Literal["beginner", "intermediate", "advanced"]] = None
    main_goal: Optional[Literal["fat_loss", "muscle_gain", "health", "return_to_sport"]] = None
    injuries: Optional[List[str]] = None
    availability: Optional[Dict[str, int]] = None
    equipment_available: Optional[Literal["none", "bodyweight", "dumbbells", "gym"]] = None


class ProfileResponse(BaseModel):
    """Profile response"""
    id: str
    created_at: datetime
    updated_at: datetime
    sex: str
    age: int
    height_cm: float
    weight_kg: float
    fitness_level: str
    main_goal: str
    injuries: List[str]
    availability: Dict[str, int]
    equipment_available: str


class ProfileListResponse(BaseModel):
    """List of profiles"""
    total: int
    limit: int
    offset: int
    profiles: List[ProfileResponse]


# ===== ANALYSES =====
class AnalysisSaveRequest(BaseModel):
    """Request to save an analysis"""
    profile_id: str
    photo_validation_status: Optional[str] = None
    measurements_cm: Dict[str, float]
    ratios: Dict[str, float]
    morphology: Dict[str, Any]
    bmi_info: Dict[str, Any]
    raw_response: Optional[Dict[str, Any]] = None


class AnalysisResponse(BaseModel):
    """Analysis response"""
    id: str
    profile_id: str
    created_at: datetime
    photo_validation_status: Optional[str] = None
    measurements_cm: Dict[str, float]
    ratios: Dict[str, float]
    morphology: Dict[str, Any]
    bmi_info: Dict[str, Any]
    raw_response: Optional[Dict[str, Any]] = None


class AnalysisListResponse(BaseModel):
    """List of analyses"""
    total: int
    limit: int
    offset: int
    analyses: List[AnalysisResponse]


# ===== PROGRAMS =====
class ProgramSaveRequest(BaseModel):
    """Request to save a program"""
    profile_id: str
    analysis_id: Optional[str] = None
    strategy: Dict[str, Any]
    program: Dict[str, Any]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProgramResponse(BaseModel):
    """Program response"""
    id: str
    profile_id: str
    analysis_id: Optional[str] = None
    created_at: datetime
    strategy: Dict[str, Any]
    program: Dict[str, Any]
    metadata: Dict[str, Any]


class ProgramListResponse(BaseModel):
    """List of programs"""
    total: int
    limit: int
    offset: int
    programs: List[ProgramResponse]


# ===== WORKOUT LOGS =====
class WorkoutLogCreate(BaseModel):
    """Request to create a workout log"""
    profile_id: str
    program_id: Optional[str] = None
    session_date: datetime
    session_name: str
    completed: bool = True
    notes: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)


class WorkoutLogResponse(BaseModel):
    """Workout log response"""
    id: str
    profile_id: str
    program_id: Optional[str] = None
    session_date: datetime
    session_name: str
    completed: bool
    notes: str
    metrics: Dict[str, Any]


class WorkoutLogListResponse(BaseModel):
    """List of workout logs"""
    total: int
    limit: int
    offset: int
    logs: List[WorkoutLogResponse]


class WorkoutStatsResponse(BaseModel):
    """Workout statistics"""
    total_sessions: int
    completed_sessions: int
    completion_rate: float
    last_7_days: int
    last_30_days: int
    last_completed: Optional[datetime] = None


# ===== PROGRESS =====
class ProgressEntryCreate(BaseModel):
    """Request to create a progress entry"""
    profile_id: str
    entry_date: datetime
    weight_kg: float = Field(..., gt=0)
    waist_cm: Optional[float] = Field(None, gt=0)
    hips_cm: Optional[float] = Field(None, gt=0)
    notes: Optional[str] = None


class ProgressEntryResponse(BaseModel):
    """Progress entry response"""
    id: str
    profile_id: str
    entry_date: datetime
    weight_kg: float
    waist_cm: Optional[float] = None
    hips_cm: Optional[float] = None
    notes: Optional[str] = None


class ProgressListResponse(BaseModel):
    """List of progress entries"""
    total: int
    limit: int
    offset: int
    entries: List[ProgressEntryResponse]


class ProgressStatsResponse(BaseModel):
    """Progress statistics"""
    last_entry: Optional[datetime] = None
    last_weight_kg: Optional[float] = None
    delta_4_weeks: Optional[float] = None
    avg_weekly_change: Optional[float] = None
    total_entries: int


# ===== PROGRAM FEEDBACK =====
class ProgramFeedbackRequest(BaseModel):
    """Request to provide feedback on a program"""
    difficulty: Literal["too_easy", "ok", "too_hard"]
    pain: List[str] = Field(default_factory=list, description="List of body parts with pain")
    notes: str = ""


class ProgramRegenerateRequest(BaseModel):
    """Request to regenerate a program"""
    save: bool = False  # Whether to save the new program

