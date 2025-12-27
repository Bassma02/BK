"""
Dépendances FastAPI réutilisables
"""
from fastapi import Header, HTTPException, status
from typing import Optional
from app.core.config import settings

async def verify_firebase_token(authorization: Optional[str] = Header(None)):
    """
    Vérifie le token Firebase depuis le header Authorization.
    
    À implémenter quand Firebase Auth sera intégré.
    Pour l'instant, retourne un placeholder.
    
    Usage dans une route:
        @router.get("/protected")
        async def protected_route(user: dict = Depends(verify_firebase_token)):
            return {"user_id": user["user_id"]}
    """
    if not settings.USE_FIREBASE_AUTH:
        # Mode développement sans auth
        return {"user_id": "dev_user", "email": "dev@example.com"}
    
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # TODO: Implémenter vérification token Firebase
    # Exemple:
    # from firebase_admin import auth
    # token = authorization.replace("Bearer ", "")
    # try:
    #     decoded_token = auth.verify_id_token(token)
    #     return {"user_id": decoded_token["uid"], "email": decoded_token.get("email")}
    # except Exception as e:
    #     raise HTTPException(status_code=401, detail="Invalid token")
    
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    return {"user_id": "placeholder", "token": token[:20]}

