# PHASE 21 ? Inventory Alert System

Generated on: 2026-12-30

## Objective
Automatically compare current inventory with predicted 26-week medicine
demand and identify shortage, normal stock, overstock and expiry risks.

## Stock alert rules
- SHORTAGE: current stock is below predicted 26-week demand.
- NORMAL: stock covers demand and is no more than 150% of demand.
- OVERSTOCK: stock is more than 150% of predicted 26-week demand.

## Expiry alert rules
- EXPIRED: expiry date is before the report generation date.
- EXPIRY URGENT: expires within 90 days.
- EXPIRY WARNING: expires within 180 days.
- LOW EXPIRY RISK: expires after 180 days.
- BATCH DATA NOT ENTERED: no batch expiry records are available.

## Actual results
- Medicines checked: 10
- Stock alerts: {'SHORTAGE': 10}
- Expiry alerts: {'BATCH DATA NOT ENTERED': 6, 'EXPIRY URGENT': 2, 'EXPIRY WARNING': 1, 'LOW EXPIRY RISK': 1}
- Overall alerts: {'CRITICAL': 10}
- Batch records checked: 5
- Missing stock or demand values: 0

## Scenario testing
- Tests passed: 7/7
- All scenarios passed: True

Scenarios cover shortage, normal stock, overstock, expired batches,
urgent expiry, expiry warning and low expiry risk.

## Recommended actions
The alert CSV includes a recommended_action column for each medicine.
Shortage alerts require replenishment review using verified stock, incoming
orders and supplier lead times. Forecast shortfalls are not confirmed
purchase quantities.

## Limitations
- Inventory values originate from Phase 17 sample inventory data.
- The 26-week forecast is based on historical sales data.
- Only 5 batch records are available.
- Missing batch records must be entered and verified.
- Batch quantity reconciliation is not complete for all records.
- The 150% overstock threshold is a configurable project rule.

## Generated files
- PHASE21_INVENTORY_ALERTS.csv
- PHASE21_BATCH_EXPIRY_ALERTS.csv
- PHASE21_SCENARIO_TESTS.csv
- PHASE21_VALIDATION.json
- PHASE21_ALERT_REPORT.md
