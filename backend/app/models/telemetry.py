from sqlalchemy import Column, Integer, Float, DateTime, String
from sqlalchemy.sql import func
from app.core.database import Base

class EnergyTelemetry(Base):
    __tablename__ = "energy_telemetry"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, index=True, nullable=False)
    power_consumption_kwh = Column(Float, nullable=False)
    carbon_emission_kg = Column(Float, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
