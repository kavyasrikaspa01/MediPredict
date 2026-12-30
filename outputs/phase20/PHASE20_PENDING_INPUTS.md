# Phase 20 - Pending Operational Inputs

The following values were not available as verified numeric inputs:

- Supplier lead time for each medicine.
- Incoming purchase orders and quantities.
- Numeric MOQ for each supplier/medicine.
- Complete batch records for all current stock.

The existing Phase 17 MOQ-adjusted order quantity is retained as a reference,
not treated as a verified numeric MOQ.

Forecast gross shortfall is demand minus current stock. It is not a final
purchase order quantity. Incoming stock, supplier lead time, safety stock
and MOQ must be verified before operational ordering.

FEFO validation uses the five supplied sample batches only. Batch records
must be completed and reconciled before applying FEFO to all inventory.
