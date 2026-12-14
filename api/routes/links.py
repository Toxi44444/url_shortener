import secrets
import string

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, delete

from fastapi.responses import RedirectResponse

from ..database import SessionDep
from ..models.links import Link
from ..schemas.links import LinkCreate, LinkResponse
from ..auth.depends import CurrentUser

router = APIRouter(prefix="/links", tags=["Links"])
redirect_router = APIRouter(tags=["Redirect"])

def generate_short_code(length: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits

    return "".join(secrets.choice(alphabet) for _ in range(length))

@router.post("/", response_model=LinkResponse, status_code=status.HTTP_201_CREATED)
async def create_link(link_data: LinkCreate, session: SessionDep, user: CurrentUser):
    code = generate_short_code()
    new_link = Link(
        original_url=str(link_data.original_url),
        short_code=code,
        user_id=user.id
    )
    session.add(new_link)
    await session.commit()
    await session.refresh(new_link)
    return new_link

@redirect_router.get("/{short_code}")
async def redirect_to_url(short_code: str, session: SessionDep):
    link = await session.scalar(select(Link).where(Link.short_code == short_code))
    if link is None:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")
    link.clicks_count += 1
    await session.commit()
    return RedirectResponse(url=link.original_url)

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
