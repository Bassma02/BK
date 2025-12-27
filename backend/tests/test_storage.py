"""
Unit tests for storage layer (memory backend).
"""
import pytest
from datetime import datetime, timedelta
from app.storage.memory_storage import InMemoryStorage


@pytest.fixture
def storage():
    """Create a fresh storage instance for each test."""
    return InMemoryStorage()


@pytest.mark.asyncio
async def test_create_and_get_profile(storage):
    """Test creating and retrieving a profile."""
    profile_data = {
        "sex": "male",
        "age": 30,
        "height_cm": 175.0,
        "weight_kg": 80.0,
        "fitness_level": "intermediate",
        "main_goal": "fat_loss",
        "injuries": [],
        "availability": {"sessions_per_week": 4, "minutes_per_session": 45},
        "equipment_available": "bodyweight"
    }
    
    created = await storage.create_profile(profile_data)
    assert created["id"] is not None
    assert created["sex"] == "male"
    assert created["age"] == 30
    assert "created_at" in created
    assert "updated_at" in created
    
    retrieved = await storage.get_profile(created["id"])
    assert retrieved is not None
    assert retrieved["id"] == created["id"]
    assert retrieved["sex"] == "male"


@pytest.mark.asyncio
async def test_update_profile(storage):
    """Test updating a profile."""
    profile_data = {
        "sex": "female",
        "age": 25,
        "height_cm": 165.0,
        "weight_kg": 60.0,
        "fitness_level": "beginner",
        "main_goal": "muscle_gain",
        "injuries": [],
        "availability": {"sessions_per_week": 3, "minutes_per_session": 40},
        "equipment_available": "dumbbells"
    }
    
    created = await storage.create_profile(profile_data)
    profile_id = created["id"]
    
    # Update
    updated = await storage.update_profile(profile_id, {"age": 26, "weight_kg": 61.0})
    assert updated is not None
    assert updated["age"] == 26
    assert updated["weight_kg"] == 61.0
    assert updated["updated_at"] >= created["updated_at"]
    
    # Non-existent profile
    result = await storage.update_profile("non-existent", {"age": 30})
    assert result is None


@pytest.mark.asyncio
async def test_save_and_get_analysis(storage):
    """Test saving and retrieving an analysis."""
    analysis_data = {
        "profile_id": "test-profile-id",
        "photo_validation_status": "ok",
        "measurements_cm": {"shoulder_width": 45.0, "hips": 38.0, "waist": 37.0},
        "ratios": {"shoulder_to_hip_ratio": 1.18, "waist_to_hip_ratio": 0.97},
        "morphology": {"type": "V", "confidence": "high", "confidence_numeric": 0.95},
        "bmi_info": {"bmi": 26.1, "category": "overweight"}
    }
    
    saved = await storage.save_analysis(analysis_data)
    assert saved["id"] is not None
    assert saved["profile_id"] == "test-profile-id"
    assert saved["morphology"]["type"] == "V"
    
    retrieved = await storage.get_analysis(saved["id"])
    assert retrieved is not None
    assert retrieved["id"] == saved["id"]


@pytest.mark.asyncio
async def test_list_analyses_by_profile(storage):
    """Test listing analyses filtered by profile_id."""
    profile_id_1 = "profile-1"
    profile_id_2 = "profile-2"
    
    # Create analyses for different profiles
    for i in range(3):
        await storage.save_analysis({
            "profile_id": profile_id_1,
            "measurements_cm": {},
            "ratios": {},
            "morphology": {"type": "V"},
            "bmi_info": {"bmi": 25.0, "category": "normal"}
        })
    
    await storage.save_analysis({
        "profile_id": profile_id_2,
        "measurements_cm": {},
        "ratios": {},
        "morphology": {"type": "A"},
        "bmi_info": {"bmi": 24.0, "category": "normal"}
    })
    
    # List for profile 1
    analyses = await storage.list_analyses(profile_id=profile_id_1)
    assert len(analyses) == 3
    assert all(a["profile_id"] == profile_id_1 for a in analyses)
    
    # List for profile 2
    analyses = await storage.list_analyses(profile_id=profile_id_2)
    assert len(analyses) == 1


@pytest.mark.asyncio
async def test_save_and_get_program(storage):
    """Test saving and retrieving a program."""
    program_data = {
        "profile_id": "test-profile-id",
        "strategy": {"strategy_type": "fat_loss", "intensity_level": "moderate"},
        "program": {"sessions_per_week": 4, "week_plan": []},
        "metadata": {}
    }
    
    saved = await storage.save_program(program_data)
    assert saved["id"] is not None
    assert saved["profile_id"] == "test-profile-id"
    
    retrieved = await storage.get_program(saved["id"])
    assert retrieved is not None
    assert retrieved["id"] == saved["id"]


@pytest.mark.asyncio
async def test_workout_logs_and_stats(storage):
    """Test workout logs and statistics."""
    profile_id = "test-profile"
    
    # Create logs
    now = datetime.utcnow()
    for i in range(5):
        await storage.save_workout_log({
            "profile_id": profile_id,
            "session_date": now - timedelta(days=i),
            "session_name": f"Week1 Day{i+1}",
            "completed": i < 3,  # First 3 completed
            "notes": ""
        })
    
    # List logs
    logs = await storage.list_workout_logs(profile_id=profile_id)
    assert len(logs) == 5
    
    # Get stats
    stats = await storage.get_workout_stats(profile_id)
    assert stats["total_sessions"] == 5
    assert stats["completed_sessions"] == 3
    assert stats["completion_rate"] == 0.6
    assert stats["last_7_days"] <= 5
    assert stats["last_30_days"] <= 5


@pytest.mark.asyncio
async def test_progress_entries_and_stats(storage):
    """Test progress entries and statistics."""
    profile_id = "test-profile"
    
    # Create entries over time
    base_date = datetime.utcnow() - timedelta(weeks=6)
    weights = [80.0, 79.5, 79.0, 78.5, 78.0, 77.5, 77.0]
    
    for i, weight in enumerate(weights):
        await storage.save_progress_entry({
            "profile_id": profile_id,
            "entry_date": base_date + timedelta(weeks=i),
            "weight_kg": weight,
            "waist_cm": 90.0 - i,
            "hips_cm": 100.0 - i
        })
    
    # List entries
    entries = await storage.list_progress_entries(profile_id=profile_id)
    assert len(entries) == 7
    
    # Get stats
    stats = await storage.get_progress_stats(profile_id)
    assert stats["last_weight_kg"] == 77.0
    assert stats["total_entries"] == 7
    assert stats["delta_4_weeks"] is not None  # Should have delta
    assert stats["avg_weekly_change"] is not None  # Should have average


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

