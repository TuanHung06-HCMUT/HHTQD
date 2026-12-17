from pathlib import Path
from collections import defaultdict,Counter
from decimal import Decimal,ROUND_HALF_UP
import csv,json

ROOT=Path(r'G:\HHTQD')
scopes={
 '12/2009 - 11/2010':('2009-12-01','2010-12-01'),
 '12/2010 - 11/2011':('2010-12-01','2011-12-01'),
 'Toan bo du lieu':('2009-12-01','2011-12-10')}
orders={scope:defaultdict(lambda:{'skus':set(),'amount':Decimal(0),'has_customer':False,'rows':0}) for scope in scopes}
total_rows=0; uk_rows=0
with (ROOT/'Online_Retail_II_LamSach_Retail_Sales.csv').open(encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        total_rows+=1
        assert row['IsValidSale']=='True'
        if row['Country']!='United Kingdom':continue
        uk_rows+=1
        for scope,(start,end) in scopes.items():
            if start<=row['InvoiceDate'][:10]<end:
                o=orders[scope][row['Invoice']]
                o['skus'].add(row['StockCode'].casefold())
                o['amount']+=Decimal(row['LineAmountGBP'])
                o['rows']+=1
                o['has_customer']|=bool(row['Customer ID'])

result={'definition':'IsValidSale=True, Country=United Kingdom; count distinct StockCode per Invoice; includes anonymous invoices and existing service/test codes',
        'source_rows':total_rows,'uk_sales_line_rows':uk_rows,'scopes':{}}
for scope,odict in orders.items():
    histogram=Counter(len(x['skus']) for x in odict.values())
    small=sum(histogram[n] for n in (1,2,3))
    count=len(odict); amount=sum((x['amount'] for x in odict.values()),Decimal(0))
    ratio=Decimal(small)/count*100
    entry={'date_range':scopes[scope],'invoice_count':count,
           'one_sku_invoices':histogram[1],'two_sku_invoices':histogram[2],'three_sku_invoices':histogram[3],
           'small_1_to_3_sku_invoice_count':small,'small_share_percent':str(ratio),
           'small_share_percent_2dp':str(ratio.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)),
           'uk_sales_amount_gbp':str(amount),'uk_aov_gbp':str(amount/count),
           'invoice_count_histogram_reconciles':sum(histogram.values())==count}
    assert entry['invoice_count_histogram_reconciles']
    assert all(1<=len(x['skus']) for x in odict.values())
    # Check numerator independently by selecting invoices from their distinct-SKU sets.
    assert small==sum(1 for x in odict.values() if 1<=len(x['skus'])<=3)
    entry['small_if_counting_lines_instead_of_distinct_skus']=sum(1 for x in odict.values() if 1<=x['rows']<=3)
    result['scopes'][scope]=entry
assert total_rows==1007913
(ROOT/'outputs/data_preparation/uk_small_orders.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
