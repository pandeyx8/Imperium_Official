from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.analysis import Analysis, User
from app.schemas.auth import AuthResponse, LoginRequest, PreferencesRequest, RegisterRequest, UserResponse
from app.services.auth import create_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


def to_response(user: User) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, name=user.name, role=user.role, preferences=user.preferences or {})


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    email = payload.email.lower()
    if (await db.execute(select(User).where(User.email == email))).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(email=email, name=payload.name.strip(), password_hash=hash_password(payload.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return AuthResponse(token=create_token(user), user=to_response(user))


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    user = (await db.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return AuthResponse(token=create_token(user), user=to_response(user))


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)) -> UserResponse:
    return to_response(user)


@router.patch("/preferences", response_model=UserResponse)
async def update_preferences(
    payload: PreferencesRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    user.preferences = payload.preferences
    await db.commit()
    await db.refresh(user)
    return to_response(user)


@router.get("/analyses")
async def saved_analyses(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    analyses = (
        await db.execute(select(Analysis).where(Analysis.owner_id == user.id).order_by(Analysis.created_at.desc()))
    ).scalars().all()
    return [
        {
            "id": str(item.id),
            "title": item.title,
            "status": item.status.value,
            "created_at": item.created_at,
            "updated_at": item.updated_at,
        }
        for item in analyses
    ]
