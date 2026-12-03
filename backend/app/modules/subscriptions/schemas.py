from pydantic import BaseModel


class SocialSummary(BaseModel):
    followers: int
    following: int
    # Whether the person asking subscribes to this profile.
    is_following: bool
