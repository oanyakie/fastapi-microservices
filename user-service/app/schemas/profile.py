import uuid
from datetime import datetime

from pydantic import BaseModel, HttpUrl


class ProfileBase(BaseModel):
    bio: str | None = None
    avatar_url: str | None = None
    location: str | None = None
    website: str | None = None


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(ProfileBase):
    pass


class ProfileResponse(ProfileBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
