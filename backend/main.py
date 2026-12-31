from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.database import SessionLocal
from sqlalchemy import text
from backend.models import Medicine
from backend.models import Inventory
from pathlib import Path
import pandas as pd
from fastapi import Query
from fastapi import HTTPException
import json
from backend.models import User
from backend.schemas import LoginRequest, RegisterRequest
from backend.security import (
    hash_password,
    verify_password,
    create_access_token
)

app = FastAPI(
    title="MediPredict API",
    description="Backend APIs for medicine forecasting, inventory management and disease surveillance.",
    version="1.0.0"
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
class ForecastRequest(BaseModel):
    medicine_id: int


@app.get("/")
def home():
    return {
        "message": "Welcome to MediPredict API",
        "status": "running"
    }


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "application": "MediPredict",
        "database": "connected"
    }

@app.get("/medicines")
def get_medicines(db: Session = Depends(get_db)):
    medicines = db.query(Medicine).order_by(Medicine.id).all()

    return [
        {
            "id": medicine.id,
            "name": medicine.name,
            "category": medicine.category
        }
        for medicine in medicines
    ]

@app.get("/inventory")
def get_inventory(db: Session = Depends(get_db)):
    inventory_records = db.query(Inventory).order_by(Inventory.id).all()

    return [
        {
            "id": item.id,
            "medicine_id": item.medicine_id,
            "current_stock": item.current_stock,
            "reorder_level": item.reorder_level,
            "batch_number": item.batch_number,
            "expiry_date": item.expiry_date
        }
        for item in inventory_records
    ]

@app.get("/disease-trends")
def get_disease_trends(
    disease: str = Query(None),
    year: int = Query(None),
    state: str = Query(None)
):
    dataset_path = (
        Path(__file__).resolve().parent.parent
        / "datasets"
        / "raw"
        / "epiclim.csv"
    )

    if not dataset_path.exists():
        return {"error": "Disease dataset not found"}

    df = pd.read_csv(dataset_path)

    # Extract the first numeric value from the Cases column.
    df["Cases_numeric"] = pd.to_numeric(
        df["Cases"].astype(str).str.extract(r"(\d+)")[0],
        errors="coerce"
    )

    if disease:
        df = df[
            df["Disease"].astype(str).str.lower() == disease.lower()
        ]

    if year:
        df = df[df["year"] == year]

    if state:
        df = df[
            df["state_ut"].astype(str).str.lower() == state.lower()
        ]

    result = (
        df.groupby(["Disease", "year"], as_index=False)
        ["Cases_numeric"]
        .sum()
        .sort_values(["year", "Disease"])
    )

    result = result.rename(
        columns={"Cases_numeric": "total_cases"}
    )

    return result.fillna(0).to_dict(orient="records")

@app.get("/forecast/{medicine_id}")
def get_medicine_forecast(
    medicine_id: int,
    db: Session = Depends(get_db)
):
    medicine = db.query(Medicine).filter(
        Medicine.id == medicine_id
    ).first()

    if not medicine:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    forecast_path = (
        Path(__file__).resolve().parent.parent
        / "outputs"
        / "phase20_26week"
        / "WEEKLY_FORECASTS_26W.csv"
    )

    if not forecast_path.exists():
        raise HTTPException(
            status_code=500,
            detail="Forecast file not found"
        )

    df = pd.read_csv(forecast_path)

    medicine_forecast = df[
        df["medicine"] == medicine.name
    ]

    records = medicine_forecast.fillna(0).to_dict(
        orient="records"
    )

    return {
        "medicine_id": medicine.id,
        "medicine_name": medicine.name,
        "forecast_horizon_weeks": len(records),
        "forecasts": records
    }

@app.post("/forecast")
def generate_forecast(
    request: ForecastRequest,
    db: Session = Depends(get_db)
):
    medicine = db.query(Medicine).filter(
        Medicine.id == request.medicine_id
    ).first()

    if not medicine:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    forecast_path = (
        Path(__file__).resolve().parent.parent
        / "outputs"
        / "phase20_26week"
        / "WEEKLY_FORECASTS_26W.csv"
    )

    if not forecast_path.exists():
        raise HTTPException(
            status_code=500,
            detail="Forecast file not found"
        )

    df = pd.read_csv(forecast_path)

    medicine_forecast = df[
        df["medicine"] == medicine.name
    ]

    if medicine_forecast.empty:
        raise HTTPException(
            status_code=404,
            detail="Forecast not available for this medicine"
        )

    return {
        "message": "Forecast retrieved successfully",
        "medicine_id": medicine.id,
        "medicine_name": medicine.name,
        "forecast_horizon_weeks": len(medicine_forecast),
        "forecasts": medicine_forecast.fillna(0).to_dict(
            orient="records"
        )
    }

@app.get("/alerts")
def get_alerts(
    medicine: str = None
):
    base_path = (
        Path(__file__).resolve().parent.parent
        / "outputs"
        / "phase21"
    )

    inventory_path = base_path / "PHASE21_INVENTORY_ALERTS.csv"
    expiry_path = base_path / "PHASE21_BATCH_EXPIRY_ALERTS.csv"

    if not inventory_path.exists() or not expiry_path.exists():
        raise HTTPException(
            status_code=500,
            detail="Phase 21 alert files not found"
        )

    inventory_df = pd.read_csv(inventory_path)
    expiry_df = pd.read_csv(expiry_path)

    if medicine:
        inventory_df = inventory_df[
            inventory_df["medicine"].str.lower() == medicine.lower()
        ]

        expiry_df = expiry_df[
            expiry_df["medicine"].str.lower() == medicine.lower()
        ]

    # Convert missing values to JSON-compatible null values.
    inventory_records = (
        inventory_df.astype(object)
        .where(pd.notna(inventory_df), None)
        .to_dict(orient="records")
    )

    expiry_records = (
        expiry_df.astype(object)
        .where(pd.notna(expiry_df), None)
        .to_dict(orient="records")
    )

    return {
        "total_inventory_alerts": len(inventory_records),
        "total_expiry_alerts": len(expiry_records),
        "inventory_alerts": inventory_records,
        "batch_expiry_alerts": expiry_records
    }

@app.get("/model-performance")
def get_model_performance():
    metrics_path = (
        Path(__file__).resolve().parent.parent
        / "outputs"
        / "phase20_26week"
        / "METRICS_26W.json"
    )

    if not metrics_path.exists():
        raise HTTPException(
            status_code=500,
            detail="Model performance file not found"
        )

    with open(metrics_path, "r", encoding="utf-8") as file:
        metrics = json.load(file)

    return metrics

@app.post("/register")
def register_user(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    # Check whether username already exists.
    existing_username = db.query(User).filter(
        User.username == request.username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )

    # Check whether email already exists.
    existing_email = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    # Hash the password before saving.
    new_user = User(
        username=request.username,
        email=request.email,
        hashed_password=hash_password(request.password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return {
            "message": "Registration successful",
            "user_id": new_user.id,
            "username": new_user.username,
            "email": new_user.email
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Registration failed"
        )


@app.post("/login")
def login_user(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.username == request.username
    ).first()

    if not user or not verify_password(
        request.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    access_token = create_access_token(user.username)

    return {
        "message": "Login successful",
        "username": user.username,
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": 1800
    }