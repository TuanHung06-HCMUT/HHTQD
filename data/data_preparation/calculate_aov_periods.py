from pathlib import Path
import csv, json
from decimal import Decimal, ROUND_HALF_UP

ROOT=Path(r'G:\HHTQD')
PERIODS=[('12/2009 - 11/2010','2009-12-01','2010-12-01'),
         ('12/2010 - 11/2011','2010-12-01','2011-12-01')]

def calculate(path, filter_valid):
    data={label:{'invoices':{},'rows':0,'customer_invoices':{},'customer_amount':Decimal(0)}
          for label,_,_ in PERIODS}
    source_rows=0; all_amount=Decimal(0)
    with path.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            source_rows+=1
            if filter_valid and row['IsValidSale']!='True': continue
            assert row['IsValidSale']=='True'
            amount=Decimal(row['LineAmountGBP'])
            assert amount==Decimal(row['Quantity'])*Decimal(row['Price'])
            assert amount>0 and row['IsExactDuplicate']=='False' and row['IsCancellation']=='False'
            all_amount+=amount
            day=row['InvoiceDate'][:10]
            for label,start,end in PERIODS:
                if start<=day<end:
                    x=data[label]; x['rows']+=1
                    invoice=row['Invoice']
                    x['invoices'][invoice]=x['invoices'].get(invoice,Decimal(0))+amount
                    if row['Customer ID']:
                        x['customer_invoices'][invoice]=1
                        x['customer_amount']+=amount
                    break
    output=[]
    for label,start,end in PERIODS:
        x=data[label]; orders=len(x['invoices']); total=sum(x['invoices'].values(),Decimal(0))
        aov=total/orders
        output.append({'period':label,'start_inclusive':start,'end_exclusive':end,
                       'line_rows':x['rows'],'distinct_orders':orders,'amount_gbp':str(total),
                       'aov_gbp':str(aov),'aov_gbp_2dp':str(aov.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)),
                       'identified_customers_only':{'orders':len(x['customer_invoices']),
                         'amount_gbp':str(x['customer_amount']),
                         'aov_gbp':str(x['customer_amount']/len(x['customer_invoices']))}})
    return {'source_rows':source_rows,'all_valid_sales_amount_gbp':str(all_amount),'periods':output}

sales=calculate(ROOT/'Online_Retail_II_LamSach_Retail_Sales.csv',False)
full=calculate(ROOT/'Online_Retail_II_LamSach.csv',True)
assert sales['periods']==full['periods']
assert sales['source_rows']==1007913 and full['source_rows']==1067371
assert sales['all_valid_sales_amount_gbp']==full['all_valid_sales_amount_gbp']=='20476260.448'
previous=Decimal(sales['periods'][0]['aov_gbp']); current=Decimal(sales['periods'][1]['aov_gbp'])
result={'definition':'SUM(LineAmountGBP) / DISTINCTCOUNT(Invoice), IsValidSale=True; includes anonymous sales',
        'periods':sales['periods'],'growth_pct':str((current/previous-1)*100),
        'growth_pct_2dp':str(((current/previous-1)*100).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)),
        'cross_check_against_full_cleaned_csv':'PASS'}
(ROOT/'outputs/data_preparation/aov_periods.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
