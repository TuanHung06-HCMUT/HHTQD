let
    T = Table.Buffer(Table.SelectColumns(online_retail_II, {"IsExactDuplicate", "MissingCustomerID", "MissingDescription", "IsCancellation", "Quantity", "Price", "IsValidSale", "IsCustomerAnalysisReady", "LineAmountGBP"})),
    N = Table.RowCount(T),
    CountWhere = (f as function) as number => Table.RowCount(Table.SelectRows(T, f)),
    Metrics = #table(type table [Metric = text, Value = number], {
        {"Source rows retained", N},
        {"Exact duplicate excess (all 8 source columns)", CountWhere(each [IsExactDuplicate])},
        {"Rows after excluding exact duplicate excess", CountWhere(each not [IsExactDuplicate])},
        {"Missing Customer ID", CountWhere(each [MissingCustomerID])},
        {"Missing Description", CountWhere(each [MissingDescription])},
        {"Cancellation rows (Invoice begins C)", CountWhere(each [IsCancellation])},
        {"Negative quantity rows", CountWhere(each [Quantity] < 0)},
        {"Zero quantity rows", CountWhere(each [Quantity] = 0)},
        {"Negative price rows", CountWhere(each [Price] < 0)},
        {"Zero price rows", CountWhere(each [Price] = 0)},
        {"Valid positive sales rows (deduplicated)", CountWhere(each [IsValidSale])},
        {"Customer analysis rows (deduplicated)", CountWhere(each [IsCustomerAnalysisReady])},
        {"Valid sales without Customer ID", CountWhere(each [IsValidSale] and [MissingCustomerID])},
        {"Signed line amount GBP (all source rows)", List.Sum(T[LineAmountGBP])},
        {"Signed line amount GBP (deduplicated)", List.Sum(Table.SelectRows(T, each not [IsExactDuplicate])[LineAmountGBP])},
        {"Positive sales amount GBP (deduplicated)", List.Sum(Table.SelectRows(T, each [IsValidSale])[LineAmountGBP])}
    })
in
    Metrics
