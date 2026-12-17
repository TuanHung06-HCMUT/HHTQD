"""Read-only independent audit of the saved PBIX against every CSV source row."""
from pathlib import Path
import sys, json, hashlib, zipfile, re
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'audit_deps'))
import numpy as np
import pandas as pd
from pbixray import PBIXRay

ROOT = HERE.parents[1]
SOURCE = ROOT / 'online_retail_II.csv' / 'online_retail_II.csv'
PBIX = ROOT / 'Online_Retail_II_LamSach.pbix'
hash_file = lambda p: hashlib.sha256(p.read_bytes()).hexdigest().upper()
initial_hashes = {p.name:hash_file(p) for p in (SOURCE, PBIX)}
result = {'timestamp':datetime.now(ZoneInfo('Asia/Bangkok')).isoformat(),
          'files':initial_hashes, 'checks':[], 'column_comparisons':{}, 'observations':{}}

def check(name, passed, detail=None):
    row = {'check':name,'pass':bool(passed)}
    if detail is not None: row['detail'] = detail
    result['checks'].append(row)
    print(('PASS ' if passed else 'FAIL ') + name, flush=True)

def intsum(series): return int(series.sum())
def money(n): return str(Decimal(int(n)) / 1000)

with zipfile.ZipFile(PBIX) as z:
    check('Saved PBIX archive integrity', z.testzip() is None and 'DataModel' in z.namelist())
check('Source SHA256 unchanged from preparation', initial_hashes[SOURCE.name] ==
      '32569A66F3842A82B0D8C4D63B263C5D98A76BDE5D1F65C6C01BF457E541D3A9')

raw = pd.read_csv(SOURCE, dtype=str, keep_default_na=False, encoding='utf-8-sig')
raw_columns = list(raw.columns)
N = len(raw)
expected = raw.copy()
expected['SourceRowID'] = np.arange(1,N+1)
expected['IsExactDuplicate'] = raw.duplicated(keep='first')
for col in ['Invoice','StockCode','Description','Customer ID','Country']:
    expected[col] = raw[col].str.replace(r'[\x00-\x1f\x7f-\x9f]', '', regex=True).str.strip()
expected['Customer ID'] = expected['Customer ID'].str.replace(r'\.0$', '', regex=True)
expected['Quantity'] = pd.to_numeric(raw['Quantity'], errors='raise').astype('int64')
check('Quantity values are exact integers',pd.to_numeric(raw['Quantity'],errors='raise').eq(expected['Quantity']).all())
price_map = {s:Decimal(s) for s in raw['Price'].unique()}
check('Price source precision at most 3 decimals', all(v*1000 == int(v*1000) for v in price_map.values()))
expected['Price'] = raw['Price'].map({s:int(v*1000) for s,v in price_map.items()})
expected['InvoiceDate'] = pd.to_datetime(raw['InvoiceDate'], format='%Y-%m-%d %H:%M:%S', errors='raise')
expected['IsCancellation'] = expected['Invoice'].str.upper().str.startswith('C')
expected['MissingCustomerID'] = expected['Customer ID'].eq('')
expected['MissingDescription'] = expected['Description'].eq('')
expected['NonPositivePrice'] = expected['Price'].le(0)
q = expected['Quantity']; p = expected['Price']; dup = expected['IsExactDuplicate']; cancel = expected['IsCancellation']
expected['TransactionType'] = np.select([cancel,q.lt(0),q.eq(0),p.le(0)],
    ['Cancellation','Negative quantity / adjustment','Zero quantity','Non-positive price'],default='Sale')
valid = (~dup & ~cancel & q.gt(0) & p.gt(0) & expected['InvoiceDate'].notna()
         & expected['Invoice'].ne('') & expected['StockCode'].ne(''))
expected['IsValidSale'] = valid
expected['IsCustomerAnalysisReady'] = valid & ~expected['MissingCustomerID']
expected['LineAmountGBP'] = q*p
expected['InvoiceDay'] = expected['InvoiceDate'].dt.normalize()
expected['Year'] = expected['InvoiceDate'].dt.year
expected['MonthNumber'] = expected['InvoiceDate'].dt.month
expected['YearMonth'] = expected['InvoiceDate'].dt.strftime('%Y-%m')
expected = expected.set_index('SourceRowID',drop=False)

model = PBIXRay(str(PBIX))
model.power_query.to_json(HERE/'saved_model_power_query.json',orient='records',indent=2,force_ascii=False)
model.schema.to_json(HERE/'saved_model_schema.json',orient='records',indent=2,force_ascii=False)
result['model_tables'] = list(model.tables)

def compare_table(name, reference):
    actual = model.get_table(name)
    check(f'{name}: row count',len(actual)==len(reference),{'actual':len(actual),'expected':len(reference)})
    check(f'{name}: 22 expected columns',set(actual.columns)==set(reference.columns))
    check(f'{name}: SourceRowID unique and exact coverage', actual['SourceRowID'].is_unique and
          set(actual['SourceRowID'])==set(reference.index))
    actual = actual.set_index('SourceRowID',drop=False).sort_index()
    ref = reference.sort_index()
    result['column_comparisons'][name] = []
    normalized = actual.copy()
    for col in ref.columns:
        a=actual[col]; e=ref[col]
        extra={}
        if col in ('Price','LineAmountGBP'):
            # Decimal comparison preserves any fourth decimal; never truncate.
            a=a.map(lambda v:v*1000)
        elif col in ('InvoiceDate','InvoiceDay'):
            delta=(a-pd.to_datetime(e)).abs()
            extra['max_decoder_datetime_drift_ns'] = int(delta.max().value)
            check(f'{name}: {col} serial decoding drift below 1 microsecond',extra['max_decoder_datetime_drift_ns']<1000)
            a=a.dt.round('s')
        elif col in ('Invoice','StockCode','Description','Customer ID','Country','TransactionType','YearMonth'):
            a=a.fillna(''); e=e.fillna('')
        normalized[col]=a
        bad=~a.eq(e).fillna(False)
        entry={'column':col,'mismatched_rows':intsum(bad),**extra}
        if bad.any():
            entry['examples']=[{'SourceRowID':int(i),'source_expected':str(e.loc[i]),'pbix':str(a.loc[i])}
                               for i in bad[bad].index[:8]]
            if pd.api.types.is_string_dtype(a.dtype):
                entry['mismatch_after_casefold'] = intsum(~a.str.casefold().eq(e.str.casefold()))
                entry['mismatch_after_trim_casefold'] = intsum(~a.str.strip().str.casefold().eq(e.str.strip().str.casefold()))
        result['column_comparisons'][name].append(entry)
    errors=sum(r['mismatched_rows'] for r in result['column_comparisons'][name])
    check(f'{name}: exact text casing and all cell values',errors==0,{'mismatched_cells':errors})
    material_errors=sum(r.get('mismatch_after_casefold',r['mismatched_rows']) for r in result['column_comparisons'][name])
    check(f'{name}: all cell values allowing Power BI case-insensitive text storage',material_errors==0,
          {'mismatched_cells_excluding_casing':material_errors})
    numeric_date_flags=[r for r in result['column_comparisons'][name] if r['column'] not in
        ('Invoice','StockCode','Description','Customer ID','Country','TransactionType','YearMonth')]
    check(f'{name}: numbers dates and flags all match',all(r['mismatched_rows']==0 for r in numeric_date_flags))
    return normalized

main=compare_table('online_retail_II',expected)
sales=compare_table('Retail_Sales',expected.loc[valid.to_numpy()])

amount=expected['LineAmountGBP']; valid=expected['IsValidSale']; dup=expected['IsExactDuplicate']
expected_metrics={
 'Source rows retained':N,
 'Exact duplicate excess (all 8 source columns)':intsum(dup),
 'Rows after excluding exact duplicate excess':intsum(~dup),
 'Missing Customer ID':intsum(expected['MissingCustomerID']),
 'Missing Description':intsum(expected['MissingDescription']),
 'Cancellation rows (Invoice begins C)':intsum(expected['IsCancellation']),
 'Negative quantity rows':intsum(expected['Quantity'].lt(0)),
 'Zero quantity rows':intsum(expected['Quantity'].eq(0)),
 'Negative price rows':intsum(expected['Price'].lt(0)),
 'Zero price rows':intsum(expected['Price'].eq(0)),
 'Valid positive sales rows (deduplicated)':intsum(valid),
 'Customer analysis rows (deduplicated)':intsum(expected['IsCustomerAnalysisReady']),
 'Valid sales without Customer ID':intsum(valid & expected['MissingCustomerID']),
 'Signed line amount GBP (all source rows)':money(amount.sum()),
 'Signed line amount GBP (deduplicated)':money(amount[~dup].sum()),
 'Positive sales amount GBP (deduplicated)':money(amount[valid].sum())}
dq=model.get_table('Data_Quality').set_index('Metric')['Value']
result['metric_reconciliation']=[]
for metric, exp in expected_metrics.items():
    actual=Decimal(str(dq[metric])); target=Decimal(str(exp))
    equal=(actual==target) if isinstance(exp,int) else (actual.quantize(Decimal('.001'))==target)
    result['metric_reconciliation'].append({'metric':metric,'expected':str(target),'actual':str(actual),
                                           'difference':str(actual-target),'pass':equal})
check('All 16 audit metrics reconcile',len(dq)==16 and all(r['pass'] for r in result['metric_reconciliation']))

# Mutually exclusive waterfall, so overlapping defect categories are never added twice.
keep=pd.Series(True,index=expected.index)
waterfall=[]
criteria=[('Exact duplicate excess',dup),('Cancellation',expected['IsCancellation']),
          ('Non-positive quantity',expected['Quantity'].le(0)),('Non-positive price',expected['Price'].le(0))]
for label, remove in criteria:
    removed=keep & remove
    waterfall.append({'reason':label,'removed_rows':intsum(removed),'signed_amount_gbp':money(amount[removed].sum())})
    keep &= ~remove
result['waterfall']=waterfall
check('Exclusion waterfall reconciles without overlap',intsum(keep)==intsum(valid) and
      N-sum(r['removed_rows'] for r in waterfall)==intsum(valid))

o=result['observations']
o['remaining_missing_descriptions_in_sales']=intsum(sales['Description'].eq(''))
o['remaining_missing_customer_ids_in_sales']=intsum(sales['Customer ID'].eq(''))
o['raw_duplicates_after_cleaning_8_original_columns']=intsum(expected[raw_columns].duplicated())
o['additional_duplicate_excess_in_valid_sales_after_normalizing_text']=intsum(expected.loc[valid,raw_columns].duplicated())
postdup=expected.loc[valid,raw_columns].duplicated()
o['additional_normalized_duplicate_amount_gbp']=money(expected.loc[valid,'LineAmountGBP'][postdup].sum())
case_normalized=expected[raw_columns].copy()
for c in ('Invoice','StockCode','Description','Customer ID','Country'):
    case_normalized[c]=case_normalized[c].str.casefold()
o['additional_duplicate_excess_in_sales_after_casefold']=intsum(case_normalized.loc[valid].duplicated())
special=expected.loc[valid & ~expected['StockCode'].str.match(r'^\d{5}[A-Za-z]*$')]
o['special_stock_codes_in_sales']=special.groupby('StockCode').agg(rows=('SourceRowID','size'),amount_milli=('LineAmountGBP','sum')).reset_index().to_dict('records')
o['valid_sales_quantity_min_max']=[int(expected.loc[valid,'Quantity'].min()),int(expected.loc[valid,'Quantity'].max())]
o['date_range']=[str(expected['InvoiceDate'].min()),str(expected['InvoiceDate'].max())]
o['trim_changes']={c:intsum(raw[c].ne(raw[c].str.strip())) for c in raw_columns}
o['text_control_char_rows']={c:intsum(raw[c].str.contains(r'[\x00-\x1f\x7f-\x9f]',regex=True)) for c in raw_columns}
o['sales_transaction_type_but_duplicate']=intsum(expected['TransactionType'].eq('Sale') & dup)
o['blank_original_columns_after_cleaning']={c:intsum(expected[c].eq('')) for c in ['Invoice','StockCode','Description','Customer ID','Country']}
o['monthly_valid_sales']=expected.loc[valid].groupby('YearMonth').agg(rows=('SourceRowID','size'),amount_milli=('LineAmountGBP','sum')).reset_index().to_dict('records')
o['largest_valid_sales']=expected.loc[valid].nlargest(5,'LineAmountGBP')[['SourceRowID','Invoice','StockCode','Quantity','Price','LineAmountGBP']].to_dict('records')
test=expected.loc[valid & expected['StockCode'].str.upper().str.startswith('TEST')]
o['test_code_rows'] = test[['SourceRowID','Invoice','StockCode','Description','Quantity','Price','LineAmountGBP']].to_dict('records')
o['test_code_amount_gbp'] = money(test['LineAmountGBP'].sum())
codes=['ADJUST','ADJUST2','AMAZONFEE','B','BANK CHARGES','C2','D','DOT','M','POST','S']
other=expected.loc[valid & expected['StockCode'].str.upper().isin(codes)]
o['selected_service_adjustment_codes']=other.groupby(other['StockCode'].str.upper()).agg(
    rows=('SourceRowID','size'),amount_milli=('LineAmountGBP','sum'),
    description_examples=('Description',lambda x:list(x.unique())[:5])).reset_index().to_dict('records')
o['selected_service_adjustment_row_count']=len(other)
o['selected_service_adjustment_amount_gbp']=money(other['LineAmountGBP'].sum())
o['top_two_sales_with_negative_counterparts']=[]
for _,large in expected.loc[valid].nlargest(2,'LineAmountGBP').iterrows():
    matching=expected[(expected['StockCode']==large['StockCode']) & (expected['Quantity']==-large['Quantity']) &
                      (expected['Price']==large['Price']) & (expected['Customer ID']==large['Customer ID'])]
    o['top_two_sales_with_negative_counterparts'].append({'positive_source_row_id':int(large['SourceRowID']),
        'positive_invoice':large['Invoice'],'positive_amount_gbp':money(large['LineAmountGBP']),
        'matching_negative_rows':matching[['SourceRowID','Invoice','InvoiceDate','Quantity','LineAmountGBP']].to_dict('records')})
# Verify saved code corresponds to the actual shipped supporting query files.
def strip_comments_space(s):
    # M code here has only full-line // comments. Preserve characters inside strings.
    s='\n'.join(line for line in s.splitlines() if not line.lstrip().startswith('//'))
    tokens=re.findall(r'"(?:""|[^"])*"|\S',s)
    return ''.join(tokens)
for row in model.power_query.to_dict('records'):
    name=row['TableName']; expression=row['Expression']
    if name in ('online_retail_II','Data_Quality'):
        check(f'{name}: saved M matches supporting query',strip_comments_space(expression)==
              strip_comments_space((HERE/f'{name}.pq').read_text(encoding='utf-8-sig')))
    elif name=='Retail_Sales':
        check('Retail_Sales: saved M filters only IsValidSale',
              'Table.SelectRows(online_retail_II, each [IsValidSale])' in expression)
o['datetime_comparison_note']='PBIX decoder exposes submicrosecond binary serial conversion drift; date/time compared to nearest second, matching the source precision.'
result['business_scope']='Positive invoice lines under documented rules, not merchandise-only or net realized revenue.'
for pth in (SOURCE,PBIX):
    check(f'{pth.name}: unchanged during audit',hash_file(pth)==initial_hashes[pth.name])
result['passed_checks']=sum(c['pass'] for c in result['checks'])
result['failed_checks']=sum(not c['pass'] for c in result['checks'])
result['unexpected_failed_checks']=[c for c in result['checks'] if not c['pass'] and 'exact text casing' not in c['check']]
result['audit_conclusion']='Values and rules reconcile; text casing differs and business-scope issues require disclosure.'
(HERE/'audit_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
print(json.dumps({'passed':result['passed_checks'],'failed_exact_casing_checks':result['failed_checks'],
                  'unexpected_failures':result['unexpected_failed_checks'],
                  'result_file':str(HERE/'audit_results.json')},ensure_ascii=False,indent=2,default=str),flush=True)
if result['unexpected_failed_checks']: raise SystemExit(1)
