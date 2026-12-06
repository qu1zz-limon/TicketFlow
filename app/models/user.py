from datetime import datetime
from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class UserRole:
    CLIENT = "client"
    MASTER = "master"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=True)
    phone: Mapped[str] = mapped_column(String(25), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(25), nullable=False, default=UserRole.CLIENT)
    tg_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, unique=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    orders_from: Mapped[list["Order"]] = relationship(
        "Order",
        foreign_keys="Order.client_id",
        back_populates="client",
    )
    orders_to: Mapped[list["Order"]] = relationship(
        "Order",
        foreign_keys="Order.master_id",
        back_populates="master",
    )


from app.models.order import Order  # noqa: E402, F401