import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile
from app.schemas.profile import ProfileCreate, ProfileUpdate


async def get_profile_by_user_id(db: AsyncSession, user_id: uuid.UUID) -> Profile | None:
    result = await db.execute(select(Profile).where(Profile.user_id == user_id))
    return result.scalar_one_or_none()


async def get_profile_by_id(db: AsyncSession, profile_id: uuid.UUID) -> Profile | None:
    result = await db.execute(select(Profile).where(Profile.id == profile_id))
    return result.scalar_one_or_none()


async def get_all_profiles(
    db: AsyncSession, skip: int = 0, limit: int = 20
) -> list[Profile]:
    result = await db.execute(select(Profile).offset(skip).limit(limit))
    return list(result.scalars().all())


async def create_profile(
    db: AsyncSession, user_id: uuid.UUID, payload: ProfileCreate
) -> Profile:
    profile = Profile(user_id=user_id, **payload.model_dump())
    db.add(profile)
    await db.flush()
    await db.refresh(profile)
    return profile


async def update_profile(
    db: AsyncSession, profile: Profile, payload: ProfileUpdate
) -> Profile:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await db.flush()
    await db.refresh(profile)
    return profile


async def delete_profile(db: AsyncSession, profile: Profile) -> None:
    await db.delete(profile)
    await db.flush()
