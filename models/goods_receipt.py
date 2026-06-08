from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from database.connection import Base


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"

    id = Column(Integer, primary_key=True, index=True)

    receipt_code = Column(String, unique=True, nullable=False)

    item_code = Column(String, nullable=False)
    item_name = Column(String, nullable=False)

    quantity_received = Column(Float, nullable=False)
    unit_of_measure = Column(String, nullable=False)

    supplier_name = Column(String, nullable=True)

    status = Column(String, default="PENDING_APPROVAL")
    # PENDING_APPROVAL, APPROVED, REJECTED

    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)

    rejected_by = Column(String, nullable=True)
    rejected_at = Column(DateTime, nullable=True)

    comment = Column(String, nullable=True)