let
    // One source row is one invoice line. Preserve all rows for reconciliation.
    Source = Csv.Document(File.Contents("G:\HHTQD\online_retail_II.csv\online_retail_II.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    OriginalColumns = Table.ColumnNames(#"Promoted Headers"),
    #"Added Source Row ID" = Table.AddIndexColumn(#"Promoted Headers", "SourceRowID", 1, 1, Int64.Type),
    // Compare the original eight values. Repeated invoice numbers alone are not duplicates.
    FirstOccurrences = Table.SelectColumns(Table.Group(#"Added Source Row ID", OriginalColumns, {{"FirstSourceRowID", each List.Min([SourceRowID]), Int64.Type}}), {"FirstSourceRowID"}),
    #"Matched First Occurrences" = Table.Join(#"Added Source Row ID", {"SourceRowID"}, FirstOccurrences, {"FirstSourceRowID"}, JoinKind.LeftOuter),
    #"Flagged Exact Duplicates" = Table.AddColumn(#"Matched First Occurrences", "IsExactDuplicate", each [FirstSourceRowID] = null, type logical),
    #"Removed Join Helper" = Table.RemoveColumns(#"Flagged Exact Duplicates", {"FirstSourceRowID"}),
    CleanText = (v as nullable text) as nullable text => if v = null then null else let t = Text.Trim(Text.Clean(v)) in if t = "" then null else t,
    #"Cleaned Text" = Table.TransformColumns(#"Removed Join Helper", {{"Invoice", CleanText, type text}, {"StockCode", CleanText, type text}, {"Description", CleanText, type text}, {"Customer ID", CleanText, type text}, {"Country", CleanText, type text}}),
    // Customer identifiers are labels, not quantities. Remove the CSV's .0 suffix only.
    #"Normalized Customer ID" = Table.TransformColumns(#"Cleaned Text", {{"Customer ID", each if _ = null then null else if Text.EndsWith(_, ".0") then Text.Start(_, Text.Length(_) - 2) else _, type text}}),
    #"Set Explicit Types" = Table.TransformColumnTypes(#"Normalized Customer ID", {{"Invoice", type text}, {"StockCode", type text}, {"Quantity", Int64.Type}, {"InvoiceDate", type datetime}, {"Price", Currency.Type}, {"Customer ID", type text}, {"Country", type text}}, "en-US"),
    #"Flagged Cancellations" = Table.AddColumn(#"Set Explicit Types", "IsCancellation", each if [Invoice] = null then false else Text.StartsWith([Invoice], "C", Comparer.OrdinalIgnoreCase), type logical),
    #"Flagged Missing Customers" = Table.AddColumn(#"Flagged Cancellations", "MissingCustomerID", each [#"Customer ID"] = null, type logical),
    #"Flagged Missing Descriptions" = Table.AddColumn(#"Flagged Missing Customers", "MissingDescription", each [Description] = null, type logical),
    #"Flagged Nonpositive Prices" = Table.AddColumn(#"Flagged Missing Descriptions", "NonPositivePrice", each [Price] <= 0, type logical),
    #"Classified Transactions" = Table.AddColumn(#"Flagged Nonpositive Prices", "TransactionType", each if [IsCancellation] then "Cancellation" else if [Quantity] < 0 then "Negative quantity / adjustment" else if [Quantity] = 0 then "Zero quantity" else if [NonPositivePrice] then "Non-positive price" else "Sale", type text),
    // Positive sales exclude duplicate excess and cancellations. Anonymous sales remain eligible.
    #"Flagged Valid Sales" = Table.AddColumn(#"Classified Transactions", "IsValidSale", each not [IsExactDuplicate] and not [IsCancellation] and [Quantity] > 0 and [Price] > 0 and [InvoiceDate] <> null and [Invoice] <> null and [StockCode] <> null, type logical),
    #"Flagged Customer Analysis Rows" = Table.AddColumn(#"Flagged Valid Sales", "IsCustomerAnalysisReady", each [IsValidSale] and not [MissingCustomerID], type logical),
    #"Added Signed Line Amount" = Table.AddColumn(#"Flagged Customer Analysis Rows", "LineAmountGBP", each [Quantity] * [Price], Currency.Type),
    #"Added Invoice Day" = Table.AddColumn(#"Added Signed Line Amount", "InvoiceDay", each Date.From([InvoiceDate]), type date),
    #"Added Year" = Table.AddColumn(#"Added Invoice Day", "Year", each Date.Year([InvoiceDay]), Int64.Type),
    #"Added Month Number" = Table.AddColumn(#"Added Year", "MonthNumber", each Date.Month([InvoiceDay]), Int64.Type),
    #"Added Year Month" = Table.AddColumn(#"Added Month Number", "YearMonth", each Date.ToText([InvoiceDay], "yyyy-MM", "en-US"), type text)
in
    #"Added Year Month"
