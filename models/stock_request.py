from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from datetime import datetime
from database.connection import Base


class StockRequest(Base):
    __tablename__ = "stock_requests"

    id = Column(Integer, primary_key=True, index=True)

    request_code = Column(String, unique=True, nullable=False)

    requesting_department = Column(String, nullable=False)
    requested_by = Column(String, nullable=False)

    status = Column(String, default="PENDING")
    # PENDING, APPROVED, REJECTED, PARTIALLY_APPROVED, RELEASED, RECEIVED, COMPLETED

    reason = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    released_by = Column(String, nullable=True)
    released_at = Column(DateTime, nullable=True)
    received_by = Column(String, nullable=True)
    received_at = Column(DateTime, nullable=True)


class StockRequestItem(Base):
    __tablename__ = "stock_request_items"

    id = Column(Integer, primary_key=True, index=True)

    request_id = Column(Integer, ForeignKey("stock_requests.id"))

    item_code = Column(String, nullable=False)
    item_name = Column(String, nullable=False)

    quantity_requested = Column(Float, nullable=False)
    quantity_approved = Column(Float, nullable=True)

    unit_of_measure = Column(String, nullable=False)

    status = Column(String, default="PENDING")