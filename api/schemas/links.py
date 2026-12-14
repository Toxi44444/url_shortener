from pydantic import BaseModel, ConfigDict, HttpUrl


class LinkCreate(BaseModel):

    original_url: HttpUrl


class LinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_url: str
    short_code: str
    clicks_count: int
    user_id: int
