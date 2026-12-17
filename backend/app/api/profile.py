"""GET /api/profile and PUT /api/profile: the logged-in user's own skin profile."""

from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, Field, StrictInt, StringConstraints

from app.api.deps import ConnectionDep, CurrentUser, ProfileServiceDep, utc_now
from app.api.errors import AppError, ErrorBody
from app.domain.common_allergens import COMMON_ALLERGENS
from app.domain.skin_profile import (
    Concern,
    Profile,
    ProfileInvalid,
    SkinType,
    Tri,
    Weather,
    build_profile,
    default_weather,
)
from app.services.profile_service import StoredProfile

router = APIRouter(prefix="/api/profile")

# Only a cap on what is read. The domain gives the real limits (30 entries of 60 characters)
# and a message the form can show.
INPUT_ENTRY_CAP = 500
INPUT_LIST_CAP = 200


class ProfileInput(BaseModel):
    skin_type: SkinType = SkinType.NOT_SURE
    acne_prone: Tri = Tri.NOT_SURE
    dehydrated: Tri = Tri.NOT_SURE
    sensitive: Tri = Tri.NOT_SURE
    top_goal: Concern
    other_concerns: list[Concern] = Field(default=[], max_length=20)
    weather: Weather
    air_conditioning: bool | None = None
    avoid_list: list[Annotated[str, StringConstraints(max_length=INPUT_ENTRY_CAP)]] = Field(
        default=[], max_length=INPUT_LIST_CAP
    )
    budget_bdt: StrictInt


class AvoidEntryView(BaseModel):
    text: str
    recognised: bool


class ProfileView(BaseModel):
    skin_type: SkinType
    acne_prone: Tri
    dehydrated: Tri
    sensitive: Tri
    top_goal: Concern
    other_concerns: list[Concern]
    weather: Weather
    air_conditioning: bool | None
    avoid_list: list[AvoidEntryView]
    budget_bdt: int

    @classmethod
    def of(cls, profile: Profile) -> "ProfileView":
        return cls(
            skin_type=profile.skin_type,
            acne_prone=profile.acne_prone,
            dehydrated=profile.dehydrated,
            sensitive=profile.sensitive,
            top_goal=profile.top_goal,
            other_concerns=list(profile.other_concerns),
            weather=profile.weather,
            air_conditioning=profile.air_conditioning,
            avoid_list=[
                AvoidEntryView(text=e.text, recognised=e.recognised) for e in profile.avoid_list
            ],
            budget_bdt=profile.budget_bdt,
        )


class ProfileResponse(BaseModel):
    profile: ProfileView | None
    version: int | None
    suggested_weather: Weather
    common_allergens: list[str]

    @classmethod
    def of(cls, stored: StoredProfile | None) -> "ProfileResponse":
        return cls(
            profile=ProfileView.of(stored.profile) if stored else None,
            version=stored.version if stored else None,
            suggested_weather=default_weather(utc_now()),
            common_allergens=list(COMMON_ALLERGENS),
        )


@router.get("", responses={401: {"model": ErrorBody}})
def read_profile(user: CurrentUser, service: ProfileServiceDep) -> ProfileResponse:
    """The saved profile, or `profile: null` before the first save."""
    return ProfileResponse.of(service.get(user.id))


@router.put("", responses={code: {"model": ErrorBody} for code in (401, 422)})
def save_profile(
    body: ProfileInput,
    user: CurrentUser,
    connection: ConnectionDep,
    service: ProfileServiceDep,
) -> ProfileResponse:
    """Saves the profile. The version rises only when a value changed."""
    try:
        profile = build_profile(
            skin_type=body.skin_type,
            acne_prone=body.acne_prone,
            dehydrated=body.dehydrated,
            sensitive=body.sensitive,
            top_goal=body.top_goal,
            other_concerns=body.other_concerns,
            weather=body.weather,
            air_conditioning=body.air_conditioning,
            avoid_list=body.avoid_list,
            budget_bdt=body.budget_bdt,
        )
    except ProfileInvalid as error:
        raise AppError(422, "invalid_profile", str(error), "Check it and try again.") from None
    stored = service.save(user.id, profile, utc_now())
    connection.commit()
    return ProfileResponse.of(stored)
