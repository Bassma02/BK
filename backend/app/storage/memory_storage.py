"""
In-memory storage implementation for development/testing.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import uuid
from app.storage.base import StorageBackend
import logging

logger = logging.getLogger(__name__)


class InMemoryStorage(StorageBackend):
    """In-memory storage backend (no persistence)."""
    
    def __init__(self):
        self._profiles: Dict[str, Dict[str, Any]] = {}
        self._analyses: Dict[str, Dict[str, Any]] = {}
        self._programs: Dict[str, Dict[str, Any]] = {}
        self._workout_logs: Dict[str, Dict[str, Any]] = {}
        self._progress_entries: Dict[str, Dict[str, Any]] = {}
        logger.info("InMemoryStorage initialized")
    
    # ===== PROFILES =====
    async def create_profile(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        profile_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        profile = {
            "id": profile_id,
            "created_at": now,
            "updated_at": now,
            **profile_data
        }
        self._profiles[profile_id] = profile
        logger.info(f"Created profile: {profile_id}")
        return profile
    
    async def get_profile(self, profile_id: str) -> Optional[Dict[str, Any]]:
        return self._profiles.get(profile_id)
    
    async def update_profile(self, profile_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if profile_id not in self._profiles:
            return None
        
        profile = self._profiles[profile_id]
        profile.update(updates)
        profile["updated_at"] = datetime.utcnow()
        logger.info(f"Updated profile: {profile_id}")
        return profile
    
    async def list_profiles(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        profiles = list(self._profiles.values())
        profiles.sort(key=lambda x: x["created_at"], reverse=True)
        return profiles[offset:offset + limit]
    
    # ===== ANALYSES =====
    async def save_analysis(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        analysis_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        analysis = {
            "id": analysis_id,
            "created_at": now,
            **analysis_data
        }
        self._analyses[analysis_id] = analysis
        logger.info(f"Saved analysis: {analysis_id}")
        return analysis
    
    async def get_analysis(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        return self._analyses.get(analysis_id)
    
    async def list_analyses(self, profile_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        analyses = list(self._analyses.values())
        
        if profile_id:
            analyses = [a for a in analyses if a.get("profile_id") == profile_id]
        
        analyses.sort(key=lambda x: x["created_at"], reverse=True)
        return analyses[offset:offset + limit]
    
    # ===== PROGRAMS =====
    async def save_program(self, program_data: Dict[str, Any]) -> Dict[str, Any]:
        program_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        program = {
            "id": program_id,
            "created_at": now,
            **program_data
        }
        self._programs[program_id] = program
        logger.info(f"Saved program: {program_id}")
        return program
    
    async def get_program(self, program_id: str) -> Optional[Dict[str, Any]]:
        return self._programs.get(program_id)
    
    async def list_programs(self, profile_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        programs = list(self._programs.values())
        
        if profile_id:
            programs = [p for p in programs if p.get("profile_id") == profile_id]
        
        programs.sort(key=lambda x: x["created_at"], reverse=True)
        return programs[offset:offset + limit]
    
    # ===== WORKOUT LOGS =====
    async def save_workout_log(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        log_id = str(uuid.uuid4())
        
        log = {
            "id": log_id,
            **log_data
        }
        self._workout_logs[log_id] = log
        logger.info(f"Saved workout log: {log_id}")
        return log
    
    async def list_workout_logs(self, profile_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        logs = list(self._workout_logs.values())
        
        if profile_id:
            logs = [l for l in logs if l.get("profile_id") == profile_id]
        
        logs.sort(key=lambda x: x.get("session_date", datetime.min), reverse=True)
        return logs[offset:offset + limit]
    
    async def get_workout_stats(self, profile_id: str) -> Dict[str, Any]:
        logs = [l for l in self._workout_logs.values() if l.get("profile_id") == profile_id]
        completed = [l for l in logs if l.get("completed", False)]
        
        now = datetime.utcnow()
        last_7_days = [l for l in completed if (now - l.get("session_date", datetime.min)).days <= 7]
        last_30_days = [l for l in completed if (now - l.get("session_date", datetime.min)).days <= 30]
        
        return {
            "total_sessions": len(logs),
            "completed_sessions": len(completed),
            "completion_rate": len(completed) / len(logs) if logs else 0.0,
            "last_7_days": len(last_7_days),
            "last_30_days": len(last_30_days),
            "last_completed": max([l.get("session_date") for l in completed], default=None)
        }
    
    # ===== PROGRESS =====
    async def save_progress_entry(self, entry_data: Dict[str, Any]) -> Dict[str, Any]:
        entry_id = str(uuid.uuid4())
        
        entry = {
            "id": entry_id,
            **entry_data
        }
        self._progress_entries[entry_id] = entry
        logger.info(f"Saved progress entry: {entry_id}")
        return entry
    
    async def list_progress_entries(self, profile_id: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        entries = [e for e in self._progress_entries.values() if e.get("profile_id") == profile_id]
        entries.sort(key=lambda x: x.get("entry_date", datetime.min), reverse=True)
        return entries[offset:offset + limit]
    
    async def get_progress_stats(self, profile_id: str) -> Dict[str, Any]:
        entries = [e for e in self._progress_entries.values() if e.get("profile_id") == profile_id]
        entries.sort(key=lambda x: x.get("entry_date", datetime.min))
        
        if not entries:
            return {
                "last_entry": None,
                "last_weight_kg": None,
                "delta_4_weeks": None,
                "avg_weekly_change": None
            }
        
        last_entry = entries[-1]
        last_weight = last_entry.get("weight_kg")
        
        # Delta last 4 weeks
        now = datetime.utcnow()
        four_weeks_ago = now - timedelta(weeks=4)
        old_entries = [e for e in entries if e.get("entry_date", datetime.min) <= four_weeks_ago]
        
        delta_4_weeks = None
        if old_entries:
            old_weight = old_entries[-1].get("weight_kg")
            if old_weight and last_weight:
                delta_4_weeks = last_weight - old_weight
        
        # Average weekly change (if we have at least 2 entries)
        avg_weekly_change = None
        if len(entries) >= 2:
            first_weight = entries[0].get("weight_kg")
            if first_weight and last_weight:
                weeks = (entries[-1].get("entry_date") - entries[0].get("entry_date")).days / 7.0
                if weeks > 0:
                    avg_weekly_change = (last_weight - first_weight) / weeks
        
        return {
            "last_entry": last_entry.get("entry_date"),
            "last_weight_kg": last_weight,
            "delta_4_weeks": delta_4_weeks,
            "avg_weekly_change": avg_weekly_change,
            "total_entries": len(entries)
        }

