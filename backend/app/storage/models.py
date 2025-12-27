"""
Internal storage models (data structures).
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field


class ProfileModel(BaseModel):
    """Profile storage model"""
    id: str
    created_at: datetime
    updated_at: datetime
    sex: str
    age: int
    height_cm: float
    weight_kg: float
    fitness_level: str
    main_goal: str
    injuries: List[str] = Field(default_factory=list)
    availability: Dict[str, int]  # sessions_per_week, minutes_per_session
    equipment_available: str


class AnalysisRecordModel(BaseModel):
    """Analysis storage model"""
    id: str
    profile_id: str
    created_at: datetime
    photo_validation_status: Optional[str] = None
    measurements_cm: Dict[str, float]
    ratios: Dict[str, float]
    morphology: Dict[str, Any]  # type, confidence_numeric, probabilities
    bmi_info: Dict[str, Any]  # bmi, category
    raw_response: Optional[Dict[str, Any]] = None


class ProgramRecordModel(BaseModel):
    """Program storage model"""
    id: str
    profile_id: str
    analysis_id: Optional[str] = None
    created_at: datetime
    strategy: Dict[str, Any]
    program: Dict[str, Any]  # weekly plan
    metadata: Dict[str, Any] = Field(default_factory=dict)


class WorkoutLogModel(BaseModel):
    """Workout log storage model"""
    id: str
    profile_id: str
    program_id: Optional[str] = None
    session_date: datetime
    session_name: str
    completed: bool
    notes: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)


class ProgressEntryModel(BaseModel):
    """Progress entry storage model"""
    id: str
    profile_id: str
    entry_date: datetime
    weight_kg: float
    waist_cm: Optional[float] = None
    hips_cm: Optional[float] = None
    notes: Optional[str] = None

