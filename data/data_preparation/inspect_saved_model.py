from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'audit_deps'))
from pbixray import PBIXRay

model = PBIXRay(str(HERE.parents[1] / 'Online_Retail_II_LamSach.pbix'))
print('TABLES', model.tables, flush=True)
for name in ('schema', 'power_query', 'relationships', 'tmschema_columns'):
    try:
        value = getattr(model, name)
        value.to_json(HERE / f'saved_model_{name}.json', orient='records', indent=2, force_ascii=False)
        if name != 'tmschema_columns':
            print(name, value.to_string(index=False), flush=True)
    except Exception as exc:
        print(name, type(exc).__name__, str(exc), flush=True)
print('DATA_QUALITY', model.get_table('Data_Quality').to_string(index=False), flush=True)
main = model.get_table('online_retail_II')
print('MAIN', main.shape, main.dtypes.to_string(), flush=True)
print(main.head(3).to_string(index=False), flush=True)
