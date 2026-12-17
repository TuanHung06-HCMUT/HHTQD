# Mục IV – Phân tích mô tả (Descriptive Analytics)

**Người thực hiện:** Nguyễn Thị Thu Thảo (2413204)
**Công cụ:** Power BI Desktop (Power Query + DAX)
**Câu hỏi:** Điều gì đã xảy ra? Gồm bảng KPI, xu hướng, Pareto, RFM và phân bố theo quốc gia.

## Các file trong thư mục

| File | Nội dung |
|---|---|
| `descriptive_dashboard.pbix` | File Power BI của dashboard phân tích mô tả |
| `descriptive_dashboard.pdf` | Bản xuất PDF của dashboard, xem được khi không cài Power BI |
| `power_query_sales_descriptive.m` | Code Power Query: nạp CSV, làm sạch, lọc phạm vi và tạo cột |
| `dax_measures.dax` | Toàn bộ measure và bảng tính DAX (KPI, thống kê mô tả, Pareto, RFM, quốc gia) |

Hình xuất từ dashboard được lưu ở `reports/figures/`.

## Dữ liệu

- Nguồn: [Online Retail II – UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii), giai đoạn 01/12/2009 – 09/12/2011.
- File CSV gốc nặng hơn 100 MB nên không đưa lên repo. Muốn chạy lại, hãy tải về rồi sửa biến `CsvPath` trong file `.m`.
- Đơn vị tiền: **GBP**.

### Phạm vi phân tích (bảng `Sales_Descriptive`)

Một dòng được giữ lại khi thỏa tất cả điều kiện sau, giống quy tắc `CustomerAnalysisReady` ở Mục III:

1. Không phải bản trùng dư trên đủ 8 cột gốc (giữ lần xuất hiện đầu tiên)
2. Hóa đơn không bắt đầu bằng `C` (giao dịch hủy)
3. `Quantity > 0` và `Price > 0`
4. Có `Customer ID`

Biểu đồ Pareto loại thêm các mã phí, điều chỉnh và thử nghiệm (`POST`, `DOT`, `M`, `BANK CHARGES`, `ADJUST`, `TEST…`, `gift_…`) qua cột `IsNonProduct`.

## Các visual và hình tương ứng trong báo cáo

| Mục | Visual | Trường / measure |
|---|---|---|
| 4.1 | Card KPI | `Total Revenue`, `Total Orders`, `Total Customers`, `AOV`, `Total Quantity` |
| 4.2 | Bảng thống kê mô tả | bảng tính `Descriptive_Stats` |
| 4.2 | Boxplot Quantity, Price (không vẽ điểm ngoại lai) | custom visual *Box and Whisker* hoặc Python visual |
| 4.3 | Doanh thu theo tháng | `YearMonth` × `Total Revenue` |
| 4.3 | Số đơn theo khung giờ | `Hour` × `Total Orders` |
| 4.4 | Pareto top 20 sản phẩm | `Description` × `Product Revenue` + `Pareto Cumulative %` |
| 4.5 | Số khách theo phân khúc RFM | bảng tính `RFM`, cột `Segment` |
| 4.6 | Top 10 quốc gia theo doanh thu | `Country` × `Total Revenue`, kèm `UK Revenue Share` |

### Quy tắc phân khúc RFM

Điểm R, F, M được chấm từ 1 đến 5 theo ngũ phân vị. Ngày tham chiếu là ngày giao dịch cuối cùng cộng 1.

| Phân khúc | Điều kiện |
|---|---|
| VIP | R ≥ 4, F ≥ 4, M ≥ 4 |
| Trung thành | R ≥ 3, F ≥ 3 |
| Tiềm năng | R ≥ 4, F ≤ 2 |
| Có nguy cơ rời bỏ | R ≤ 2, F ≥ 3 |
| Đã rời bỏ / Ngủ đông | R ≤ 2, F ≤ 2 |
| Cần chú ý | còn lại |

## Kết quả chính (để đối chiếu với dashboard)

Các số dưới đây được tính độc lập bằng Python trên cùng phạm vi dữ liệu. Dashboard Power BI dựng đúng theo file `.m` và `.dax` sẽ cho ra các số này. Bảng chi tiết nằm ở `data/processed/descriptive/`.

| Chỉ số | Giá trị |
|---|---|
| Số dòng trong phạm vi | 779.425 |
| Tổng doanh thu | £17.374.804,27 |
| Số đơn hàng | 36.969 |
| Số khách hàng | 5.878 |
| AOV | £469,98 |
| Tổng số lượng bán | 10.513.952 |
| Tháng doanh thu cao nhất | 11/2010 (£1,17M) và 11/2011 (£1,16M) |
| Giờ có nhiều đơn nhất | 12h (6.170 đơn) |
| Số mã sản phẩm tạo 80% doanh thu | 1.002 / 4.620 mã (21,7%) |
| Nhóm RFM đông nhất | Đã rời bỏ / Ngủ đông: 1.639 khách (27,9%) |
| Nhóm RFM đóng góp doanh thu lớn nhất | VIP: 21,6% số khách, 67,9% doanh thu |
| Tỷ trọng doanh thu của Anh | 82,8% |

*Ghi chú:* nếu không bỏ dòng trùng (bỏ bước 6 trong file `.m`), số liệu sẽ là 805.549 dòng, £17.743.429,18, AOV £479,95. Đây là bộ số trong bản báo cáo trước.

*Ngoại lệ cần biết:* hai đơn rất lớn là 581483 (80.995 sản phẩm PAPER CRAFT, LITTLE BIRDIE) và 541431 (74.215 sản phẩm MEDIUM CERAMIC TOP STORAGE JAR). Cả hai đều có hóa đơn hủy đối ứng (C581484, C541433). Theo quy tắc ở Mục III, các dòng dương này vẫn được giữ, nên hai sản phẩm trên vẫn nằm trong top Pareto.

## Cách dựng lại dashboard

1. Tải `online_retail_II.csv` từ UCI.
2. Mở Power BI Desktop, chọn **Get Data → Blank Query → Advanced Editor**, dán nội dung file `power_query_sales_descriptive.m` vào, sửa `CsvPath`, rồi đặt tên query là `Sales_Descriptive`. Bấm **Close & Apply**.
3. Vào **Modeling → New measure / New table**, lần lượt dán các công thức trong `dax_measures.dax`.
4. Dựng các visual theo bảng ở trên.
