"""Export the saved PBIX tables to UTF-8 CSV, then verify their contents."""
from pathlib import Path
import sys, json, hashlib, gc
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'audit_deps'))
import pandas as pd
from pbixray import PBIXRay

ROOT = HERE.parents[1]
PBIX = ROOT / 'Online_Retail_II_LamSach.pbix'
before_hash = hashlib.sha256(PBIX.read_bytes()).hexdigest()
model = PBIXRay(str(PBIX))
outputs = [
    ('online_retail_II', 'Online_Retail_II_LamSach.csv', 1067371),
    ('Retail_Sales', 'Online_Retail_II_LamSach_Retail_Sales.csv', 1007913),
    ('Data_Quality', 'Online_Retail_II_LamSach_Data_Quality.csv', 16),
]
report = {'timestamp':datetime.now(ZoneInfo('Asia/Bangkok')).isoformat(),
          'source_pbix':str(PBIX), 'pbix_sha256':before_hash, 'encoding':'UTF-8 with BOM',
          'delimiter':',', 'outputs':[]}

for table, filename, expected_count in outputs:
    target=ROOT/filename
    if target.exists():
        raise FileExistsError(f'Will not overwrite an existing export: {target}')
    frame=model.get_table(table)
    if 'SourceRowID' in frame:
        frame=frame.sort_values('SourceRowID').reset_index(drop=True)
        # Source timestamps have second precision; decoded serials can drift by nanoseconds.
        frame['InvoiceDate']=frame['InvoiceDate'].dt.round('s').dt.strftime('%Y-%m-%d %H:%M:%S')
        frame['InvoiceDay']=frame['InvoiceDay'].dt.strftime('%Y-%m-%d')
    assert len(frame)==expected_count
    print(f'Exporting {table}: {len(frame):,} rows',flush=True)
    frame.to_csv(target,index=False,encoding='utf-8-sig',lineterminator='\n',na_rep='')
    # Read the entire result back as text so identifiers and empty values cannot be inferred incorrectly.
    restored=pd.read_csv(target,dtype=str,keep_default_na=False,encoding='utf-8-sig')
    assert restored.shape==frame.shape, (restored.shape,frame.shape)
    assert list(restored.columns)==list(frame.columns)
    for col in frame:
        if col=='Value' and table=='Data_Quality':
            for observed, expected in zip(restored[col],frame[col]):
                assert abs(Decimal(observed)-Decimal(str(expected)))<Decimal('0.00000001')
        else:
            expected=frame[col].astype('string').fillna('')
            assert restored[col].astype('string').eq(expected).all(), f'CSV mismatch in {table}.{col}'
    item={'table':table,'path':str(target),'rows':len(restored),'columns':len(restored.columns),
          'bytes':target.stat().st_size,'all_cells_roundtrip':'PASS'}
    if 'LineAmountGBP' in restored:
        total=sum(map(Decimal,restored['LineAmountGBP']),Decimal(0))
        expected_total=sum(frame['LineAmountGBP'],Decimal(0))
        assert total==expected_total
        item['line_amount_gbp']=str(total)
        ids=pd.to_numeric(restored['SourceRowID'])
        assert ids.is_unique
        item['source_row_id_unique']=True
    report['outputs'].append(item)
    print(json.dumps(item,ensure_ascii=False),flush=True)
    del frame,restored
    gc.collect()

assert hashlib.sha256(PBIX.read_bytes()).hexdigest()==before_hash
report['pbix_unchanged']=True
(HERE/'csv_export_verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('CSV EXPORT AND FULL ROUNDTRIP VERIFICATION: PASS',flush=True)
