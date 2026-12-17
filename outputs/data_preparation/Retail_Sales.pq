let
    Source = online_retail_II,
    // This is a positive-sales view, not net revenue after returns.
    #"Kept Valid Positive Sales" = Table.SelectRows(Source, each [IsValidSale])
in
    #"Kept Valid Positive Sales"
