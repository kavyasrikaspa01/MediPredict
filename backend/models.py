from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    UniqueConstraint,
    func
)

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Inventory(Base):
    __tablename__ = "inventory"

    __table_args__ = (
        UniqueConstraint(
            "medicine_id",
            "batch_number",
            name="uq_medicine_batch"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(
        Integer,
        ForeignKey("medicines.id"),
        nullable=False
    )
    current_stock = Column(Integer, default=0, nullable=False)
    reorder_level = Column(Integer, default=0, nullable=False)
    batch_number = Column(String(100), nullable=True)
    expiry_date = Column(Date, nullable=True)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )


class ForecastRecord(Base):
    __tablename__ = "forecast_records"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(
        Integer,
        ForeignKey("medicines.id"),
        nullable=False
    )
    forecast_date = Column(Date, nullable=False)
    predicted_demand = Column(Float, nullable=False)
    model_name = Column(String(100), default="DeepAR")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
