from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from database.connection import Base


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)

    movement_type = Column(String, nullable=False)
    # IN, OUT, RELEASE, RETURN, ADJUSTMENT

    item_code = Column(String, nullable=False)
    item_name = Column(String, nullable=False)

    quantity = Column(Float, nullable=False)
    unit_of_measure = Column(String, nullable=False)

    from_location = Column(String, nullable=True)
    to_location = Column(String, nullable=True)

    reference_type = Column(String, nullable=True)
    reference_code = Column(String, nullable=True)

    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)