from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


from .users import Base


class Link(Base):
    __tablename__ = 'links'

    id: Mapped[int] = mapped_column(primary_key=True)
    original_url: Mapped[str] = mapped_column(nullable=False)
    short_code: Mapped[str] = mapped_column(unique=True, index=True, nullable=False)
    clicks_count: Mapped[int] = mapped_column(default=0)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), nullable=False)
