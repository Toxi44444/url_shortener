import secrets
import string

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as postgresql_insert

from fastapi.responses import RedirectResponse

from ..database import SessionDep
from ..models.links import Link
from ..schemas.links import LinkCreate, LinkResponse
from ..auth.depends import CurrentUser

router = APIRouter(prefix="/links", tags=["Links"])
redirect_router = APIRouter(tags=["Redirect"])

MAX_SHORT_CODE_ATTEMPTS = 5


def generate_short_code(length: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits

    return "".join(secrets.choice(alphabet) for _ in range(length))


@router.post("/", response_model=LinkResponse, status_code=status.HTTP_201_CREATED)
async def create_link(link_data: LinkCreate, session: SessionDep, user: CurrentUser):
    for _ in range(MAX_SHORT_CODE_ATTEMPTS):
        statement = (
            postgresql_insert(Link)
            .values(
                original_url=str(link_data.original_url),
                short_code=generate_short_code(),
                clicks_count=0,
                user_id=user.id,
            )
            .on_conflict_do_nothing(index_elements=[Link.short_code])
            .returning(Link)
        )
        result = await session.execute(statement)
        new_link = result.scalar_one_or_none()
        if new_link is not None:
            await session.commit()
            return new_link

    await session.rollback()
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Не удалось создать уникальную короткую ссылку",
    )


@redirect_router.get("/{short_code}")
async def redirect_to_url(short_code: str, session: SessionDep):
    statement = (
        update(Link)
        .where(Link.short_code == short_code)
        .values(clicks_count=Link.clicks_count + 1)
        .returning(Link.original_url)
    )
    original_url = await session.scalar(statement)
    if original_url is None:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")
    await session.commit()
    return RedirectResponse(url=original_url)


@router.get("/", response_model=list[LinkResponse])
async def get_links(session: SessionDep, user: CurrentUser):
    result = await session.execute(select(Link).where(Link.user_id == user.id))
    links = result.scalars().all()
    return links


@router.delete("/{short_code}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(short_code: str, session: SessionDep, user: CurrentUser):
    link = await session.scalar(select(Link).where(Link.short_code == short_code))

    if link is None:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")

    if link.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нельзя удалить чужую ссылку"
        )

    await session.delete(link)
    await session.commit()
