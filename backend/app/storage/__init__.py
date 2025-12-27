"""
Storage layer for BodyFit AI.

Supports multiple backends:
- memory: In-memory storage (for development/testing)
- firebase: Firebase Firestore (for production)
"""
from app.storage.base import StorageBackend
from app.storage.memory_storage import InMemoryStorage
from app.storage.firebase_storage import FirebaseStorage
from app.core.config import settings

def get_storage_backend() -> StorageBackend:
    """
    Returns the appropriate storage backend based on STORAGE_BACKEND env var.
    
    Defaults to 'memory' if not set.
    """
    backend_type = getattr(settings, 'STORAGE_BACKEND', 'memory').lower()
    
    if backend_type == 'firebase':
        return FirebaseStorage()
    else:
        return InMemoryStorage()

