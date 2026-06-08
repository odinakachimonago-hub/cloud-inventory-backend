from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database.connection import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)

    role_name = Column(String, unique=True, nullable=False)

    status = Column(String, default="ACTIVE")

    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    first_name = Column(String, nullable=False)

    last_name = Column(String, nullable=False)

    email = Column(String, unique=True, nullable=False)

    role_name = Column(String, nullable=False)

    department_name = Column(String, nullable=False)

    status = Column(String, default="ACTIVE")

    created_at = Column(DateTime, default=datetime.utcnow)