from pathlib import Path
import json
import pandas as pd

root = Path(r'G:\HHTQD')
source = root / 'online_retail_II.csv' / 'online_retail_II.csv'
df = pd.read_csv(source, dtype=str, keep_default_na=False, encoding='utf-8-sig')
cols = list(df.columns)
q = pd.to_numeric(df['Quantity'], errors='coerce')
p = pd.to_numeric(df['Price'], errors='coerce')
d = pd.to_datetime(df['InvoiceDate'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
c = df['Invoice'].str.strip().str.upper().str.startswith('C')
missing = {col: int(df[col].str.strip().eq('').sum()) for col in cols}
duplicates = df.duplicated(keep='first')
sales = (~c) & q.gt(0) & p.gt(0) & d.notna()
summary = {
    'source': str(source), 'rows': len(df), 'columns': cols,
    'missing': missing, 'exact_duplicate_excess': int(duplicates.sum()),
    'cancelled_rows': int(c.sum()), 'quantity_negative': int(q.lt(0).sum()),
    'quantity_zero': int(q.eq(0).sum()), 'price_negative': int(p.lt(0).sum()),
    'price_zero': int(p.eq(0).sum()),
    'invalid_quantity': int(q.isna().sum()), 'invalid_price': int(p.isna().sum()),
    'invalid_date': int(d.isna().sum()),
    'date_min': str(d.min()), 'date_max': str(d.max()),
    'customer_id_fractional': int((pd.to_numeric(df['Customer ID'],errors='coerce').dropna() % 1 != 0).sum()),
    'whitespace_changed': {col:int(df[col].ne(df[col].str.strip()).sum()) for col in cols},
    'positive_sales_rows': int(sales.sum()),
    'positive_sales_missing_customer': int((sales & df['Customer ID'].str.strip().eq('')).sum()),
    'signed_line_amount': round(float((q*p).sum()), 4),
    'positive_sales_amount': round(float((q[sales]*p[sales]).sum()), 4),
    'deduplicated_rows': int((~duplicates).sum()),
    'valid_sales_deduplicated_rows': int((sales & ~duplicates).sum()),
    'customer_analysis_deduplicated_rows': int((sales & ~duplicates & df['Customer ID'].str.strip().ne('')).sum()),
    'valid_sales_deduplicated_missing_customer': int((sales & ~duplicates & df['Customer ID'].str.strip().eq('')).sum()),
    'deduplicated_signed_amount': round(float((q[~duplicates]*p[~duplicates]).sum()), 4),
    'deduplicated_positive_sales_amount': round(float((q[sales & ~duplicates]*p[sales & ~duplicates]).sum()), 4),
    'unique_invoices': int(df['Invoice'].nunique()),
    'unique_customer_ids_nonblank': int(df.loc[df['Customer ID'].ne(''),'Customer ID'].nunique()),
    'country_values': sorted(df['Country'].unique().tolist()),
    'quantity_min': float(q.min()), 'quantity_max':float(q.max()),
    'price_min':float(p.min()), 'price_max':float(p.max()),
}
out = root / 'outputs' / 'data_preparation'
out.mkdir(parents=True, exist_ok=True)
(out/'source_profile.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
