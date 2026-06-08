from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from database.connection import Base


class StockAdjustment(Base):
    __tablename__ = "stock_adjustments"

    id = Column(Integer, primary_key=True, index=True)

    adjustment_code = Column(String, unique=True, nullable=False)

    item_code = Column(String, nullable=False)
    item_name = Column(String, nullable=False)

    adjustment_quantity = Column(Float, nullable=False)
    unit_of_measure = Column(String, nullable=False)

    reason = Column(String, nullable=False)

    status = Column(String, default="PENDING_APPROVAL")

    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)

    rejected_by = Column(String, nullable=True)
    rejected_at = Column(DateTime, nullable=True)