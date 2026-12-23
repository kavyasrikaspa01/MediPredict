
# MediPredict - Phase 17
## Dynamic Medicine Inventory Optimization

### Objective
To support medicine inventory decisions using demand statistics,
supplier lead times, current stock, reorder points, and expiry information.

### Features developed
1. Historical weekly demand analysis.
2. Demand variability calculation.
3. Safety stock calculation.
4. Supplier lead-time input.
5. Reorder point calculation.
6. Reorder status identification.
7. Suggested order quantity with MOQ consideration.
8. Stock coverage calculation.
9. Historical expiry-risk analysis.
10. Batch-wise expiry tracking.
11. FEFO (First Expiry, First Out) prioritization.
12. Batch stock reconciliation.
13. Inventory validation and output generation.

### Results
- Medicines analyzed: 10
- Medicines requiring reorder: 5
- Total suggested order quantity: 1,994 units
- Medicines with high historical expiry risk: 3
- Sample batch records: 5
- Batches requiring expiry attention: 2
- Units in attention-required sample batches: 500
- Medicines with missing batch records: 6
- Validation checks passed: 9 out of 9

### Important assumptions and limitations
- Current stock and supplier inputs used in this demonstration are sample values.
- Reorder point calculations use historical average weekly demand,
  not DeepAR forecast demand.
- Historical expiry risk is based on dataset records.
- Sample batch records are not actual pharmacy batch records.
- Actual batch-level inventory must be entered by pharmacy staff.
- FEFO ordering is demonstrated using the available sample batches.
- Reorder thresholds and expiry-risk categories are project-level
  assumptions and should be configurable in real deployment.

### Output files
- final_inventory_summary.csv
- fefo_batch_inventory.csv
- batch_stock_reconciliation.csv
- phase17_validation_report.csv
