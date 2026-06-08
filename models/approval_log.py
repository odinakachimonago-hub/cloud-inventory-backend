from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database.connection import Base


class ApprovalLog(Base):
    __tablename__ = "approval_logs"

    id = Column(Integer, primary_key=True, index=True)

    reference_type = Column(String, nullable=False)
    reference_code = Column(String, nullable=False)

    action = Column(String, nullable=False)
    # APPROVED, REJECTED, PARTIALLY_APPROVED, RELEASED, RECEIVED

    performed_by = Column(String, nullable=False)
    comment = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)