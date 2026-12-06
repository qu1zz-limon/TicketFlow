import enum
from sqlalchemy import Column, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELED = "cancelled"


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("client_id", "client_order_number", name="uq_client_order_number"),
    )

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("user.id"), nullable=True)
    master_id = Column(Integer, ForeignKey("user.id"), nullable=True)
    client_order_number = Column(Integer, nullable=True)
    title = Column(String(120), nullable=False)
    description = Column(Text, nullable=False, default="")
    photo_path = Column(String(255), nullable=True)
    resolution_summary = Column(Text, nullable=True)
    status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.PENDING)

    client = relationship("User", foreign_keys=[client_id], back_populates="orders_from")
    master = relationship("User", foreign_keys=[master_id], back_populates="orders_to")