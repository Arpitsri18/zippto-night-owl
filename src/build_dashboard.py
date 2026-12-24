import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB
import duckdb, numpy as np, pandas as pd, base64, json
con=duckdb.connect(str(DB),read_only=True)
df=con.sql("select customer_id, store_id, city, hr, cal_week, gmv, net_revenue, cm_full, on_time::int ot, refund_gmv from order_econ order by ts_ist").df()
cs=sorted(df.customer_id.unique()); cmap={c:i for i,c in enumerate(cs)}
grp=pd.read_csv(RAW/'experiment_assignment.csv').set_index('customer_id').experiment_group
stores=sorted(df.store_id.unique()); smap={s:i for i,s in enumerate(stores)}
wks=sorted(df.cal_week.unique()); wmap={w:i for i,w in enumerate(wks)}
b=lambda a: base64.b64encode(a.tobytes()).decode()
d=dict(
 n=len(df), cust=b(df.customer_id.map(cmap).values.astype('<u2')), store=b(df.store_id.map(smap).values.astype('u1')),
 hr=b(df.hr.values.astype('u1')), wk=b(df.cal_week.map(wmap).values.astype('u1')),
 gmv=b(df.gmv.round().values.astype('<i2')), net=b((df.net_revenue*4).round().values.astype('<i2')), cm=b((df.cm_full*4).round().values.astype('<i2')),
 ot=b(df.ot.values.astype('u1')), grp=b(np.array([1 if grp[c]=='free_delivery' else 0 for c in cs],dtype='u1')),
 stores=stores, scity=[ con.sql(f"select any_value(city) from order_econ where store_id='{s}'").fetchall()[0][0] for s in stores],
 weeks=[str(w)[:10] for w in wks], ncust=len(cs))
# index.html is a static page that fetches data.json
(ROOT/'dashboard/data.json').write_text(json.dumps(d)); print('wrote data.json')
# compact parquet for the Streamlit app (deployable without the raw data)
full=con.sql("select order_id, customer_id, store_id, city, ts_ist, hr, hour_band, is_night, experiment_group, cal_week, post_launch, gmv, discount, delivery_fee, refund_gmv, net_revenue, cm_variable, cm_full, on_time, delivered_minutes from order_econ").df()
full.to_parquet(ROOT/'data/orders_econ.parquet',index=False); print(len(full),'rows parquet')
