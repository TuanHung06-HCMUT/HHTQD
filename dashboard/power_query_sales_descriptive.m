// =====================================================================
// HHTQD - Nhom 08 - Muc IV: Phan tich mo ta
// Query: Sales_Descriptive
// Cach dung: Power BI > Get Data > Blank Query > Advanced Editor,
//            dan toan bo doan nay vao, doi CsvPath thanh duong dan file
//            online_retail_II.csv tren may ban, roi dat ten query la
//            Sales_Descriptive.
// =====================================================================
let
    // 1. Duong dan file CSV goc (tai tu UCI, khong up len GitHub vi > 100 MB)
    CsvPath = "C:\Users\YOUR_NAME\Downloads\online_retail_II.csv",

    // 2. Doc CSV: UTF-8, dau phay, 8 cot
    Source = Csv.Document(
        File.Contents(CsvPath),
        [Delimiter = ",", Columns = 8, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Renamed = Table.RenameColumns(Promoted, {{"Customer ID", "CustomerID"}}),

    // 3. Lam sach cot van ban: bo ky tu dieu khien, khoang trang dau/cuoi,
    //    chuoi rong -> null; bo hau to ".0" trong CustomerID
    CleanText = (t) =>
        if t = null then null
        else let s = Text.Trim(Text.Clean(t)) in if s = "" then null else s,
    Cleaned = Table.TransformColumns(
        Renamed,
        {
            {"Invoice", CleanText, type text},
            {"StockCode", CleanText, type text},
            {"Description", CleanText, type text},
            {"Country", CleanText, type text},
            {"CustomerID",
                each let s = CleanText(_) in
                    if s = null then null
                    else if Text.EndsWith(s, ".0") then Text.Start(s, Text.Length(s) - 2)
                    else s,
                type text}
        }
    ),

    // 4. Chuyen kieu so va ngay gio (culture en-US cho dinh dang ngay trong CSV)
    Typed = Table.TransformColumnTypes(
        Cleaned,
        {{"Quantity", Int64.Type}, {"Price", type number}, {"InvoiceDate", type datetime}},
        "en-US"
    ),

    // 5. Chi so dong nguon de truy vet (giong SourceRowID o Muc III)
    Indexed = Table.AddIndexColumn(Typed, "SourceRowID", 1, 1, Int64.Type),

    // 6. Bo phan trung du tren du 8 cot goc, giu lan xuat hien dau tien.
    //    Dong nhat voi quy tac cua Muc III. Neu muon tai lap dung so 805.549 dong
    //    trong ban bao cao hien tai (khong bo trung), hay xoa buoc nay va doi
    //    buoc 7 thanh: Filtered = Table.SelectRows(Indexed, ...)
    Sorted = Table.Buffer(Table.Sort(Indexed, {{"SourceRowID", Order.Ascending}})),
    Deduplicated = Table.Distinct(
        Sorted,
        {"Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "CustomerID", "Country"}
    ),

    // 7. Pham vi phan tich mo ta: dong ban hop le va co ma khach hang
    //    (tuong ung CustomerAnalysisReady = TRUE o Muc III)
    Filtered = Table.SelectRows(
        Deduplicated,
        each [Invoice] <> null
            and not Text.StartsWith(Text.Upper([Invoice]), "C")
            and [StockCode] <> null
            and [InvoiceDate] <> null
            and [Quantity] <> null and [Quantity] > 0
            and [Price] <> null and [Price] > 0
            and [CustomerID] <> null
    ),

    // 8. Cot bo sung
    WithAmount = Table.AddColumn(Filtered, "LineAmountGBP", each [Quantity] * [Price], type number),
    WithDay = Table.AddColumn(WithAmount, "InvoiceDay", each Date.From([InvoiceDate]), type date),
    WithYearMonth = Table.AddColumn(WithDay, "YearMonth", each Date.ToText(Date.From([InvoiceDate]), "yyyy-MM"), type text),
    WithHour = Table.AddColumn(WithYearMonth, "Hour", each Time.Hour(Time.From([InvoiceDate])), Int64.Type),

    // 9. Co danh dau ma phi / dieu chinh / thu nghiem (khong phai hang hoa),
    //    dung de loai khoi bieu do Pareto san pham
    NonProductCodes = {"POST", "DOT", "M", "D", "C2", "S", "B", "CRUK", "PADS",
                       "BANK CHARGES", "ADJUST", "ADJUST2", "AMAZONFEE"},
    Final = Table.AddColumn(
        WithHour,
        "IsNonProduct",
        each let code = Text.Upper([StockCode]) in
            List.Contains(NonProductCodes, code)
            or Text.StartsWith(code, "TEST")
            or Text.StartsWith(code, "GIFT_"),
        type logical
    )
in
    Final
