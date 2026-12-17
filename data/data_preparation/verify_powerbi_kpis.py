from pathlib import Path
import sys,json,hashlib,zipfile
from decimal import Decimal,ROUND_HALF_UP

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'audit_deps'))
from pbixray import PBIXRay
ROOT=HERE.parents[1]
path=ROOT/'Online_Retail_II_LamSach.pbix'
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    if 'Report/Layout' in z.namelist():
        layout=json.loads(z.read('Report/Layout').decode('utf-16-le'))
        pages=[s.get('displayName') for s in layout['sections']]
    else:
        pages=[json.loads(z.read(n).decode('utf-8-sig')).get('displayName')
               for n in z.namelist() if n.startswith('Report/definition/pages/') and n.endswith('/page.json')]
    assert 'AOV va SKU' in pages,pages
model=PBIXRay(str(path))
expected_aov=json.loads((HERE/'aov_periods.json').read_text(encoding='utf8'))
expected_sku=json.loads((HERE/'uk_small_orders.json').read_text(encoding='utf8'))
aov=model.get_table('KPI_AOV')
sku=model.get_table('KPI_SKU_UK')
summary=model.get_table('KPI_TongQuan')
assert len(aov)==2 and len(sku)==3 and len(summary)==6
q2=lambda v:Decimal(str(v)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
for p in expected_aov['periods']:
    row=aov.loc[aov['Ky'].eq(p['period'])].iloc[0]
    assert row['So hoa don']==p['distinct_orders']
    assert Decimal(str(row['Gia tri ban (GBP)']))==Decimal(p['amount_gbp'])
    assert q2(row['AOV (GBP)'])==Decimal(p['aov_gbp_2dp'])
    if p['period']=='12/2010 - 11/2011':
        assert q2(Decimal(str(row['Tang truong AOV']))*100)==Decimal(expected_aov['growth_pct_2dp'])
for p,expected in expected_sku['scopes'].items():
    label=p if p!='Toan bo du lieu' else 'Toan bo du lieu (2009-2011)'
    row=sku.loc[sku['Ky'].eq(label)].iloc[0]
    assert row['Hoa don UK']==expected['invoice_count']
    assert row['Hoa don 1-3 SKU']==expected['small_1_to_3_sku_invoice_count']
    assert row['Hoa don 1 SKU']==expected['one_sku_invoices']
    assert row['Hoa don 2 SKU']==expected['two_sku_invoices']
    assert row['Hoa don 3 SKU']==expected['three_sku_invoices']
    assert q2(Decimal(str(row['Ty trong 1-3 SKU']))*100)==Decimal(expected['small_share_percent_2dp'])
dq=model.get_table('Data_Quality').set_index('Metric')['Value']
assert dq['Source rows retained']==1067371
assert dq['Valid positive sales rows (deduplicated)']==1007913
assert q2(dq['Positive sales amount GBP (deduplicated)'])==Decimal('20476260.45')
try:
    model.dax_tables.to_json(HERE/'saved_kpi_dax_tables.json',orient='records',indent=2,force_ascii=False)
except AttributeError:
    pass
result={'pbix':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'report_pages':pages,'kpi_aov':aov.to_dict('records'),'kpi_sku_uk':sku.to_dict('records'),
        'kpi_summary':summary.to_dict('records'),'kpi_reconciliation':'PASS','archive_integrity':'PASS',
        'existing_quality_controls':'PASS'}
(HERE/'powerbi_kpi_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str),encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
