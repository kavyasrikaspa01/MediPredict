import pandas as pd

from backend.database import SessionLocal
from backend.models import Medicine

csv_path = "outputs/phase20_26week/WEEKLY_FORECASTS_26W.csv"

df = pd.read_csv(csv_path)
medicine_names = sorted(df["medicine"].dropna().unique())

db = SessionLocal()

try:
    added = 0

    for name in medicine_names:
        existing = db.query(Medicine).filter(
            Medicine.name == name
        ).first()

        if not existing:
            db.add(Medicine(name=name))
            added += 1

    db.commit()

    print(f"MEDICINES ADDED: {added}")
    print("\nREGISTERED MEDICINES:")

    medicines = db.query(Medicine).order_by(Medicine.id).all()

    for medicine in medicines:
        print(medicine.id, medicine.name)

except Exception:
    db.rollback()
    raise

finally:
    db.close()
