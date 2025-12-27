"""
Base interfaces for storage backends.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid


class StorageBackend(ABC):
    """Abstract base class for storage backends."""
    
    # ===== PROFILES =====
    @abstractmethod
    async def create_profile(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new profile. Returns created profile with id."""
        pass
    
    @abstractmethod
    async def get_profile(self, profile_id: str) -> Optional[Dict[str, Any]]:
        """Get profile by ID. Returns None if not found."""
        pass
    
    @abstractmethod
    async def update_profile(self, profile_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update profile. Returns updated profile or None if not found."""
        pass
    
    @abstractmethod
    async def list_profiles(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        """List profiles with pagination."""
        pass
    
    # ===== ANALYSES =====
    @abstractmethod
    async def save_analysis(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save an analysis record. Returns saved analysis with id."""
        pass
    
    @abstractmethod
    async def get_analysis(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        """Get analysis by ID."""
        pass
    
    @abstractmethod
    async def list_analyses(self, profile_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        """List analyses, optionally filtered by profile_id."""
        pass
    
    # ===== PROGRAMS =====
    @abstractmethod
    async def save_program(self, program_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a program record. Returns saved program with id."""
        pass
    
    @abstractmethod
    async def get_program(self, program_id: str) -> Optional[Dict[str, Any]]:
        """Get program by ID."""
        pass
    
    @abstractmethod
    async def list_programs(self, profile_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        """List programs, optionally filtered by profile_id."""
        pass
    
    # ===== WORKOUT LOGS =====
    @abstractmethod
    async def save_workout_log(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a workout log entry."""
        pass
    
    @abstractmethod
    async def list_workout_logs(self, profile_id: Optional[str] = None, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        """List workout logs, optionally filtered by profile_id."""
        pass
    
    @abstractmethod
    async def get_workout_stats(self, profile_id: str) -> Dict[str, Any]:
        """Get workout statistics for a profile."""
        pass
    
    # ===== PROGRESS =====
    @abstractmethod
    async def save_progress_entry(self, entry_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a progress entry."""
        pass
    
    @abstractmethod
    async def list_progress_entries(self, profile_id: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        """List progress entries for a profile."""
        pass
    
    @abstractmethod
    async def get_progress_stats(self, profile_id: str) -> Dict[str, Any]:
        """Get progress statistics for a profile."""
        pass

