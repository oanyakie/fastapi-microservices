import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import TokenData, get_current_user, require_role
from app.schemas.profile import ProfileCreate, ProfileResponse, ProfileUpdate
from app.services.profile import (
    create_profile,
    delete_profile,
    get_all_profiles,
    get_profile_by_id,
    get_profile_by_user_id,
    update_profile,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me/profile", response_model=ProfileResponse)
async def get_my_profile(
    current_user: Annotated[TokenData, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProfileResponse:
    profile = await get_profile_by_user_id(db, current_user.user_id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


@router.post("/me/profile", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_my_profile(
    payload: ProfileCreate,
    current_user: Annotated[TokenData, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProfileResponse:
    existing = await get_profile_by_user_id(db, current_user.user_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Profile already exists"
        )
    return await create_profile(db, current_user.user_id, payload)


@router.patch("/me/profile", response_model=ProfileResponse)
async def update_my_profile(
    payload: ProfileUpdate,
    current_user: Annotated[TokenData, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProfileResponse:
    profile = await get_profile_by_user_id(db, current_user.user_id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return await update_profile(db, profile, payload)


@router.get(
    "/",
    response_model=list[ProfileResponse],
    dependencies=[Depends(require_role("admin", "moderator"))],
)
async def list_profiles(
    skip: int = 0,
    limit: int = 20,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> list[ProfileResponse]:
    return await get_all_profiles(db, skip=skip, limit=limit)


@router.get(
    "/{profile_id}",
    response_model=ProfileResponse,
    dependencies=[Depends(require_role("admin", "moderator"))],
)
async def get_profile(
    profile_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProfileResponse:
    profile = await get_profile_by_id(db, profile_id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


@router.delete(
    "/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("admin"))],
)
async def delete_profile_admin(
    profile_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    profile = await get_profile_by_id(db, profile_id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    await delete_profile(db, profile)
