# backend/model.py

from sqlalchemy import Column, Integer, String, TIMESTAMP, Text
from database import Base
from sqlalchemy.sql import func

class Complaint(Base):

    __tablename__ = "complaints"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    citizen_name = Column(String)

    phone_number = Column(String)

    area = Column(String)

    complaint_type = Column(String)

    priority_level = Column(String)

    status = Column(String)

    assigned_department = Column(String)

    complaint_description = Column(Text)

    created_at = Column(
        TIMESTAMP(timezone=True),
        server_default=func.now()
    )