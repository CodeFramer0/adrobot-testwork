from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class LocalStream(Base):
    __tablename__ = "local_streams"

    id: Mapped[int] = mapped_column(primary_key=True)
    campaign_id: Mapped[int] = mapped_column(Integer, nullable=False)
    stream_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    stream_name: Mapped[str] = mapped_column(String, default="")
    is_dirty: Mapped[bool] = mapped_column(Boolean, default=False)

    offers: Mapped[list["LocalOffer"]] = relationship(
        back_populates="stream", cascade="all, delete-orphan"
    )


class LocalOffer(Base):
    __tablename__ = "local_offers"

    id: Mapped[int] = mapped_column(primary_key=True)
    local_stream_id: Mapped[int] = mapped_column(
        ForeignKey("local_streams.id", ondelete="CASCADE"), nullable=False
    )
    offer_id: Mapped[int] = mapped_column(Integer, nullable=False)
    offer_name: Mapped[str] = mapped_column(String, default="")
    share: Mapped[int] = mapped_column(Integer, default=0)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    state: Mapped[str] = mapped_column(String(20), default="active")
    source: Mapped[str] = mapped_column(String(20), default="keitaro")

    stream: Mapped["LocalStream"] = relationship(back_populates="offers")
