import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PostView(Base):
    __tablename__ = "post_views"
    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND visitor_id IS NULL) OR "
            "(user_id IS NULL AND visitor_id IS NOT NULL)",
            name="ck_post_views_exactly_one_identity",
        ),
        Index("ix_post_views_post_id_viewed_at", "post_id", "viewed_at"),
        Index("uq_post_views_post_user", "post_id", "user_id", unique=True, postgresql_where=text("user_id IS NOT NULL")),
        Index("uq_post_views_post_visitor", "post_id", "visitor_id", unique=True, postgresql_where=text("visitor_id IS NOT NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    post_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    visitor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    post: Mapped["Post"] = relationship(back_populates="views")
    user: Mapped["User | None"] = relationship(back_populates="views")
