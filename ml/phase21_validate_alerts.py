from pathlib import Path
import pandas as pd
import json

out = Path("outputs/phase21")
alerts = pd.read_csv(out / "PHASE21_INVENTORY_ALERTS.csv")

def stock_alert(stock, demand):
    if stock < demand:
        return "SHORTAGE"
    if stock > 1.5 * demand:
        return "OVERSTOCK"
    return "NORMAL"

def expiry_alert(days):
    if days < 0:
        return "EXPIRED"
    if days <= 90:
        return "EXPIRY URGENT"
    if days <= 180:
        return "EXPIRY WARNING"
    return "LOW EXPIRY RISK"

tests = [
    ("Shortage", stock_alert(100, 200), "SHORTAGE"),
    ("Normal", stock_alert(200, 200), "NORMAL"),
    ("Overstock", stock_alert(400, 200), "OVERSTOCK"),
    ("Expired batch", expiry_alert(-1), "EXPIRED"),
    ("Urgent expiry", expiry_alert(30), "EXPIRY URGENT"),
    ("Expiry warning", expiry_alert(120), "EXPIRY WARNING"),
    ("Low expiry risk", expiry_alert(200), "LOW EXPIRY RISK"),
]

results = [
    {"test": name, "actual": actual, "expected": expected,
     "status": "PASSED" if actual == expected else "FAILED"}
    for name, actual, expected in tests
]

pd.DataFrame(results).to_csv(
    out / "PHASE21_SCENARIO_TESTS.csv", index=False
)

validation_path = out / "PHASE21_VALIDATION.json"
validation = json.loads(validation_path.read_text(encoding="utf-8"))
validation["scenario_tests_passed"] = sum(
    r["status"] == "PASSED" for r in results
)
validation["scenario_tests_total"] = len(results)
validation["all_scenario_tests_passed"] = all(
    r["status"] == "PASSED" for r in results
)
validation["actual_medicines_all_have_shortage"] = bool(
    (alerts["stock_alert"] == "SHORTAGE").all()
)
validation_path.write_text(json.dumps(validation, indent=4), encoding="utf-8")

print(pd.DataFrame(results).to_string(index=False))
print("\nScenario tests:", validation["scenario_tests_passed"], "/", len(results))
print("All scenario tests passed:", validation["all_scenario_tests_passed"])
