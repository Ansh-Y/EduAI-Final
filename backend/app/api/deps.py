import os
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token, get_password_hash
from app.models.entities import User, Institution, RevokedToken

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise credentials_exception

    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    jti = payload.get("jti")
    if jti:
        revoked = db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first()
        if revoked:
            raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()

    # Fallback lookup by email in case of ephemeral serverless DB container switch
    email = payload.get("email")
    if user is None and email:
        user = db.query(User).filter(User.email == email.lower()).first()

    # If running on Vercel ephemeral SQLite without external DATABASE_URL and user registered in another container,
    # restore the signed JWT user record safely into this container's DB
    if user is None and os.getenv("VERCEL") and not os.getenv("DATABASE_URL") and email:
        default_inst = db.query(Institution).first()
        user = User(
            id=user_id,
            email=email.lower(),
            hashed_password=get_password_hash("ephemeral-restored-session"),
            full_name=payload.get("full_name") or email.split("@")[0],
            role=payload.get("role") or "student",
            institution_id=payload.get("institution_id") or (default_inst.id if default_inst else None),
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive or non-existent user",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def require_role(allowed_roles: list):
    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted for role: {current_user.role}. Required one of: {allowed_roles}"
            )
        return current_user
    return role_checker
