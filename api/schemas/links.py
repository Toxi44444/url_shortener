from pydantic import BaseModel, ConfigDict, HttpUrl

# 1. Схема для создания ссылки (что присылает юзер в POST-запросе)
class LinkCreate(BaseModel):
    # HttpUrl сам проверит, что юзер прислал нормальную ссылку с http:// или https://, а не просто текст
    original_url: HttpUrl

# 2. Схема ответа (что возвращаем клиенту)
class LinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_url: str
    short_code: str
    clicks_count: int
    user_id: int
