from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database.connection import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)

    department_name = Column(String, unique=True, nullable=False)

    department_type = Column(String, nullable=True)
    # Examples: OPERATIONS, STORES, KITCHEN, ENGINEERING, FINANCE

    status = Column(String, default="ACTIVE")

    created_at = Column(DateTime, default=datetime.utcnow)

    updated_at = Column(DateTime, default=datetime.utcnow)