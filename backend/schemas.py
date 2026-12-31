from datetime import date
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=72)


class LoginResponse(BaseModel):
    message: str
    username: str


class MedicineResponse(BaseModel):
    id: int
    name: str
    category: Optional[str] = None


class InventoryResponse(BaseModel):
    id: int
    medicine_id: int
    current_stock: int
    reorder_level: int
    batch_number: Optional[str] = None
    expiry_date: Optional[date] = None


class DiseaseTrendResponse(BaseModel):
    disease: str
    year: int
    cases: int


class ForecastRequest(BaseModel):
    medicine_id: int
    horizon: int = Field(default=26, ge=1, le=26)


class ForecastResponse(BaseModel):
    medicine_id: int
    medicine_name: str
    forecast_date: date
    predicted_demand: float


class AlertResponse(BaseModel):
    medicine_name: str
    alert_type: str
    severity: str
    message: str


class ModelPerformanceResponse(BaseModel):
    model_name: str
    metrics: Dict[str, Any]
