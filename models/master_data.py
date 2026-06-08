from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from database.connection import Base


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)

    item_code = Column(String, unique=True, nullable=False)

    item_name = Column(String, nullable=False)

    item_type = Column(String, nullable=False)

    unit_of_measure = Column(String, nullable=False)

    current_stock = Column(Float, default=0)

    minimum_stock = Column(Float, default=0)

    cost_per_unit = Column(Float, default=0)

    status = Column(String, default="ACTIVE")

    created_at = Column(DateTime, default=datetime.utcnow)

    updated_at = Column(DateTime, default=datetime.utcnow)