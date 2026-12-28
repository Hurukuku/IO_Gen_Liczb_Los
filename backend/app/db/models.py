import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Draw(Base):
    __tablename__ = "draws"
    __table_args__ = (
        CheckConstraint(
            "generator IN ('lcg', 'bbs', 'baserandom', 'xorshift32', 'xorshift64', 'randomorg')",
            name="ck_draws_generator",
        ),
        CheckConstraint("max_value >= 1", name="ck_draws_max_value"),
        Index("ix_draws_session_id", "session_id"),
        Index("ix_draws_generator", "generator"),
        Index("ix_draws_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    generator: Mapped[str] = mapped_column(String(20), nullable=False)
    seed: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    max_value: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )

    numbers: Mapped[list["DrawNumber"]] = relationship(
        back_populates="draw",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DrawNumber(Base):
    __tablename__ = "draw_numbers"
    __table_args__ = (Index("ix_draw_numbers_value", "value"),)

    draw_id: Mapped[int] = mapped_column(
        BIGINT_PK,
        ForeignKey("draws.id", ondelete="CASCADE"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[int] = mapped_column(Integer, nullable=False)

    draw: Mapped[Draw] = relationship(back_populates="numbers")


class SchemaMigration(Base):
    __tablename__ = "schema_migrations"

    version: Mapped[str] = mapped_column(String(64), primary_key=True)
    applied_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
    )
