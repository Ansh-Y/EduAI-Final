from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token, decode_token
from app.models.entities import User, Institution, RevokedToken
from app.schemas.schemas import LoginRequest, RegisterRequest, Token, UserResponse
from app.api.deps import get_current_user, oauth2_scheme

router = APIRouter()

@router.post("/login", response_model=Token)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email.lower()).first()
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account is deactivated")

    user.last_login = datetime.now(timezone.utc)
    db.commit()

    access_token = create_access_token(
        subject=user.id,
        role=user.role,
        institution_id=user.institution_id,
        email=user.email,
        full_name=user.full_name
    )
    refresh_token = create_refresh_token(subject=user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "institution_id": user.institution_id,
            "department_id": user.department_id,
            "avatar_url": user.avatar_url
        }
    }

@router.post("/register", response_model=Token)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    if request.role and request.role.lower() != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public self-registration is restricted to Student accounts. Faculty, HOD, and Admin accounts must be provisioned by a University Admin.",
        )

    if len(request.password or "") < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long.")

    existing = db.query(User).filter(User.email == request.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    institution = None
    if request.institution_code:
        institution = db.query(Institution).filter(Institution.code == request.institution_code).first()
    if not institution:
        institution = db.query(Institution).first()

    inst_id = institution.id if institution else None

    new_user = User(
        email=request.email.lower(),
        hashed_password=get_password_hash(request.password),
        full_name=request.full_name,
        role="student",
        institution_id=inst_id,
        department_id=request.department_id,
        is_active=True,
        is_verified=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access_token = create_access_token(
        subject=new_user.id,
        role=new_user.role,
        institution_id=new_user.institution_id,
        email=new_user.email,
        full_name=new_user.full_name
    )
    refresh_token = create_refresh_token(subject=new_user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": new_user.id,
            "email": new_user.email,
            "full_name": new_user.full_name,
            "role": new_user.role,
            "institution_id": new_user.institution_id,
            "department_id": new_user.department_id
        }
    }

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/refresh")
def refresh_token_endpoint(refresh_token: str, db: Session = Depends(get_db)):
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    jti = payload.get("jti")
    if jti and db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first():
        raise HTTPException(status_code=401, detail="Refresh token has been revoked")

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    new_access = create_access_token(
        subject=user.id,
        role=user.role,
        institution_id=user.institution_id,
        email=user.email,
        full_name=user.full_name
    )
    return {"access_token": new_access, "token_type": "bearer"}


@router.post("/logout")
def logout_endpoint(
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = decode_token(token) or {}
    jti = payload.get("jti")
    if jti:
        existing = db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first()
        if not existing:
            exp_ts = payload.get("exp")
            expires_dt = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if isinstance(exp_ts, (int, float)) else None
            db.add(RevokedToken(token_jti=jti, user_id=current_user.id, expires_at=expires_dt))
            db.commit()
    return {"message": "Signed out cleanly"}


@router.get("/demo-status")
def get_demo_status():
    return {"allow_demo_autologin": bool(settings.ALLOW_DEMO_AUTOLOGIN)}


@router.get("/institution")
def get_public_institution_branding(db: Session = Depends(get_db)):
    """Public read-only institution branding metadata for login screen, sidebar, and portals."""
    inst = db.query(Institution).filter(Institution.code == "DEMO-UNIV").first() or db.query(Institution).first()
    if not inst:
        return {
            "id": None,
            "name": "Demo University",
            "code": "DEMO-UNIV",
            "domain": "eduai.edu",
            "primary_color": "#245B49",
        }
    return {
        "id": inst.id,
        "name": inst.name,
        "code": inst.code,
        "domain": inst.domain,
        "primary_color": inst.primary_color,
    }


@router.post("/demo-login/{role}", response_model=Token)
def demo_login_endpoint(role: str, db: Session = Depends(get_db)):
    """Server-gated evaluator demo login controlled strictly by ALLOW_DEMO_AUTOLOGIN environment flag."""
    if not settings.ALLOW_DEMO_AUTOLOGIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo quick-login is disabled in this environment.",
        )

    role_email_map = {
        "admin": "admin@eduai.edu",
        "hod": "hod.cs@eduai.edu",
        "teacher": "teacher.alan@eduai.edu",
        "student": "student1@eduai.edu",
    }
    target_email = role_email_map.get(role.lower())
    if not target_email:
        raise HTTPException(status_code=400, detail="Unsupported demo role")

    user = db.query(User).filter(User.email == target_email).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="Seeded demo account unavailable")

    access_token = create_access_token(
        subject=user.id,
        role=user.role,
        institution_id=user.institution_id,
        email=user.email,
        full_name=user.full_name,
    )
    refresh_token = create_refresh_token(subject=user.id)
    user.last_login = datetime.now(timezone.utc)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "institution_id": user.institution_id,
            "department_id": user.department_id,
            "avatar_url": user.avatar_url,
        },
    }
