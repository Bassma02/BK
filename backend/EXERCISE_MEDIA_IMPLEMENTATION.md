# 🖼️ Exercise Media URLs - Implementation Guide

## 📋 Overview

This document describes the V1 implementation for providing exercise media URLs (GIFs/images) to the Flutter frontend.

**Problem**: ExerciseDB `gifUrl` is often `null`, leaving Flutter without visual references.

**Solution**: Multi-tier fallback system ensuring `mediaUrl` is **never null**.

---

## 🏗️ Architecture

### Strategy: Priority-Based Fallback

```
1. ExerciseDB gifUrl (if available and valid)
   ↓ (if null/invalid)
2. Target-based default image (abs → core image, chest → upper body image, etc.)
   ↓ (if target not mapped)
3. BodyPart-based default image
   ↓ (if bodyPart not mapped)
4. Generic fallback image
```

### Implementation Files

- **`backend/app/utils/exercise_media.py`** - Core media resolution logic
- **`backend/app/schemas/exercise.py`** - Added `mediaUrl: str` field to `Exercise`
- **`backend/app/schemas/program.py`** - Added `mediaUrl: Optional[str]` to `ExercisePrescription`
- **`backend/app/services/exercise_service.py`** - Enriches exercises with `mediaUrl`
- **`backend/app/services/recommendation_service.py`** - Enriches recommended exercises
- **`backend/app/services/program_service.py`** - Adds `mediaUrl` to program prescriptions

---

## 📊 Data Flow

### 1. Exercise List/Detail Endpoints

```
GET /api/v1/exercises
GET /api/v1/exercises/{id}
```

**Flow**:
1. Load exercise from `exercises.json`
2. Call `enrich_exercise_with_media(exercise_data)`
3. Returns `Exercise` with `mediaUrl` field (never null)

### 2. Recommendations Endpoint

```
GET /api/v1/recommendations
POST /api/v1/recommendations/generate
```

**Flow**:
1. Score exercises
2. For each scored exercise: `enrich_exercise_with_media(ex_dict)`
3. Returns `RecommendedExercise` with `exercise.mediaUrl` (never null)

### 3. Program Generation Endpoint

```
POST /api/v1/programs/generate
```

**Flow**:
1. Generate exercise prescriptions
2. For each prescription: `resolve_exercise_media_url(exercise_dict, gif_url)`
3. Returns `ExercisePrescription` with `mediaUrl` field (optional, but provided when available)

---

## 🔧 Code Changes

### New Module: `exercise_media.py`

**Key Functions**:
- `resolve_exercise_media_url(exercise_data, gif_url)` → Returns URL string (never null)
- `enrich_exercise_with_media(exercise_data)` → Adds `mediaUrl` field to exercise dict

**Fallback Logic**:
```python
# Priority 1: ExerciseDB gifUrl
if gif_url and gif_url.strip() and gif_url.lower() != "null":
    if gif_url.startswith(("http://", "https://")):
        return gif_url

# Priority 2: Target-based mapping
target = exercise_data.get('target', '').lower().strip()
if target in TARGET_TO_DEFAULT_IMAGE:
    return TARGET_TO_DEFAULT_IMAGE[target]

# Priority 3: BodyPart-based mapping
body_part = exercise_data.get('bodyPart', '').lower().strip()
if body_part in TARGET_TO_DEFAULT_IMAGE:
    return TARGET_TO_DEFAULT_IMAGE[body_part]

# Priority 4: Generic fallback
return DEFAULT_FALLBACK_IMAGE
```

### Schema Updates

**`Exercise` model**:
```python
class Exercise(BaseModel):
    # ... existing fields ...
    mediaUrl: str = Field(..., description="URL to exercise GIF/image (never null, with fallback)")
```

**`ExercisePrescription` model**:
```python
class ExercisePrescription(BaseModel):
    # ... existing fields ...
    mediaUrl: Optional[str] = Field(None, description="URL to exercise GIF/image (for Flutter display)")
```

---

## 📍 Image Hosting (V1)

### Current Implementation

**V1 uses Unsplash placeholder images**:
- Base URL pattern: `https://images.unsplash.com/photo-{id}?w=400&h=400&fit=crop`
- Different images for different muscle groups:
  - Core/Abs: Generic fitness image
  - Upper Body: Upper body workout image
  - Lower Body: Lower body workout image

**Why Unsplash for V1?**:
- ✅ Free, no API key required
- ✅ Reliable CDN
- ✅ Works immediately
- ✅ Good enough for MVP

**Limitations**:
- ⚠️ Not exercise-specific (generic muscle group images)
- ⚠️ Not actual exercise GIFs
- ⚠️ May change if Unsplash updates their service

### Future Migration Path

**V2 Options** (when ready):
1. **Firebase Storage**: Host actual exercise GIFs
   - Upload exercise-specific GIFs
   - URL pattern: `https://firebasestorage.googleapis.com/v0/b/{bucket}/o/exercises%2F{exercise_id}.gif`
2. **CDN (Cloudflare/CloudFront)**: Host static assets
   - URL pattern: `https://cdn.bodyfit.ai/exercises/{exercise_id}.gif`
3. **ExerciseDB API**: Fetch real GIFs if API becomes available
   - URL pattern: `https://api.exercisedb.io/exercises/{id}/gif`

**Migration Strategy**:
- Update `TARGET_TO_DEFAULT_IMAGE` mapping
- Or add `EXERCISE_ID_TO_MEDIA_URL` mapping
- No code changes needed in services (only config update)

---

## 📝 Example JSON Responses

### Exercise List Response

```json
{
  "total": 9859,
  "limit": 10,
  "offset": 0,
  "exercises": [
    {
      "id": "exdb_0001",
      "name": "3/4 sit-up",
      "source": {
        "provider": "ExerciseDB",
        "source_id": "0001",
        "gifUrl": null
      },
      "bodyPart": "waist",
      "target": "abs",
      "equipment": "body weight",
      "type": "core",
      "mediaUrl": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop"
    }
  ]
}
```

### Recommendation Response

```json
{
  "morphology": "V",
  "goal": "weight_loss",
  "recommendations": [
    {
      "exercise": {
        "id": "exdb_0123",
        "name": "squat",
        "target": "quads",
        "mediaUrl": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop"
      },
      "score": 95.5,
      "reason": "Lower body exercise (target: quads)"
    }
  ]
}
```

### Program Generation Response

```json
{
  "strategy": { ... },
  "program": {
    "sessions_per_week": 3,
    "week_plan": [
      {
        "day": 1,
        "session_type": "full_body",
        "main_workout": [
          {
            "exercise_id": "exdb_0123",
            "exercise_name": "squat",
            "target": "quads",
            "body_part": "legs",
            "equipment": "body weight",
            "mediaUrl": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop",
            "sets": 3,
            "reps": 12,
            "rest_seconds": 60,
            "reason": "Lower body exercise (target: quads)"
          }
        ]
      }
    ]
  }
}
```

---

## 🎯 Flutter Integration

### Simple Usage

```dart
// In Flutter widget
Image.network(
  exercise.mediaUrl,  // Always available, never null
  width: 200,
  height: 200,
  fit: BoxFit.cover,
  errorBuilder: (context, error, stackTrace) {
    // Fallback widget (should rarely trigger)
    return Icon(Icons.fitness_center);
  },
)
```

### For Program Exercises

```dart
// ExercisePrescription.mediaUrl may be null for warm-up/cool-down
// But it's provided when available
if (prescription.mediaUrl != null) {
  Image.network(prescription.mediaUrl!);
} else {
  // Use default placeholder
  Icon(Icons.fitness_center);
}
```

---

## ✅ Backward Compatibility

**No Breaking Changes**:
- ✅ Existing endpoints work unchanged
- ✅ New `mediaUrl` field is **additive only**
- ✅ `source.gifUrl` still available (for reference)
- ✅ All existing response fields preserved

**Migration Path**:
- Flutter can use `mediaUrl` immediately
- Old code using `source.gifUrl` continues to work
- Gradual migration possible

---

## 🔄 Future Enhancements (V2+)

### 1. Exercise-Specific Images

**Option A**: Manual mapping file
```json
{
  "exdb_0001": "https://cdn.bodyfit.ai/exercises/3-4-sit-up.gif",
  "exdb_0002": "https://cdn.bodyfit.ai/exercises/45-side-bend.gif"
}
```

**Option B**: Firebase Storage with naming convention
- Upload: `exercises/{exercise_id}.gif`
- URL: `https://firebasestorage.googleapis.com/.../exercises%2F{exercise_id}.gif`

### 2. Dynamic Image Generation

- Use AI to generate exercise images (future)
- Or fetch from exercise video APIs

### 3. Multiple Media Types

```python
class ExerciseMedia(BaseModel):
    gifUrl: Optional[str] = None
    imageUrl: Optional[str] = None
    videoUrl: Optional[str] = None
    thumbnailUrl: str  # Always available
```

---

## 📊 Coverage

**Current Status**:
- ✅ All exercises have `mediaUrl` (never null)
- ✅ Fallback covers all common targets (abs, chest, legs, etc.)
- ✅ Generic fallback for unknown targets
- ✅ Works for warm-up/cool-down exercises

**Target Coverage**:
- Core/Abs: ✅
- Upper Body (chest, shoulders, arms, back): ✅
- Lower Body (legs, glutes, calves): ✅
- Cardio/Full Body: ✅
- Specialized (neck, levator scapulae, etc.): ✅ (with generic fallback)

---

## 🧪 Testing

### Manual Test

```bash
# Test exercise endpoint
curl http://localhost:8000/api/v1/exercises?limit=5

# Verify all exercises have mediaUrl field
# Verify mediaUrl is never null
```

### Expected Behavior

1. **Exercise with gifUrl**: Uses gifUrl
2. **Exercise without gifUrl, target="abs"**: Uses abs default image
3. **Exercise with unknown target**: Uses generic fallback
4. **All exercises**: Have `mediaUrl` field present

---

## 📝 Configuration

### Update Default Images

Edit `backend/app/utils/exercise_media.py`:

```python
TARGET_TO_DEFAULT_IMAGE = {
    "abs": "https://your-cdn.com/images/abs-default.jpg",
    # ... add more mappings
}
```

### Change Fallback Image

```python
DEFAULT_FALLBACK_IMAGE = "https://your-cdn.com/images/generic-exercise.jpg"
```

---

## 🚀 Deployment Notes

**V1 (Current)**:
- ✅ No external dependencies
- ✅ No API keys required
- ✅ Works immediately
- ✅ Unsplash images (free tier)

**V2 (Future)**:
- Upload exercise GIFs to Firebase Storage
- Update `TARGET_TO_DEFAULT_IMAGE` or add `EXERCISE_ID_TO_MEDIA_URL`
- No code changes needed (only config)

---

## ✅ Summary

**What Was Implemented**:
1. ✅ `mediaUrl` field added to `Exercise` (never null)
2. ✅ `mediaUrl` field added to `ExercisePrescription` (optional)
3. ✅ Multi-tier fallback system (gifUrl → target → bodyPart → generic)
4. ✅ Integration in all exercise-returning endpoints
5. ✅ Backward compatible (no breaking changes)

**Flutter Ready**:
- ✅ `exercise.mediaUrl` always available
- ✅ `prescription.mediaUrl` available when exercise has media
- ✅ Simple `Image.network(exercise.mediaUrl)` works

**Next Steps** (V2):
- Replace Unsplash placeholders with actual exercise GIFs
- Host on Firebase Storage or CDN
- Update mapping (no code changes needed)

---

**Implementation Date**: 2025-12-27  
**Status**: ✅ Complete and Ready for Flutter Integration

