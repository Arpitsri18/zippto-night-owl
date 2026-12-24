import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB
import duckdb, sys, pathlib
DATA=str(ROOT/'data')
con=duckdb.connect(str(DB))
con.execute((ROOT/'sql/02_unit_economics.sql').read_text().replace('${RAW}',DATA))
q=lambda s: con.sql(s).df()
ns=con.sql("select count(*) from store_nights").fetchall()[0][0]; allocated=con.sql("select sum(store_cost) from order_econ where is_night").fetchall()[0][0]
assert abs(allocated-2300.0*ns)<1, f'night store cost not fully allocated: {allocated} vs {2300.0*ns} ({ns} store-nights)'
print(f'store cost check OK: {ns} store-nights x 2300 = {allocated:,.0f} allocated')
pd=__import__('pandas'); pd.set_option('display.width',250); pd.set_option('display.max_columns',30)
print(q("select count(*) n, sum(store_cost) sc from order_econ where is_night"))
print(q("select 'pre' p,hour_band, count(*) n, avg(gmv) aov, avg(net_revenue) nr, avg(rider_cost) rc, avg(store_cost) sc, avg(cm_variable) cmv, avg(cm_full) cmf from order_econ where not post_launch group by all union all select 'post',hour_band, count(*) n, avg(gmv), avg(net_revenue), avg(rider_cost), avg(store_cost), avg(cm_variable), avg(cm_full) from order_econ where post_launch group by all order by 1,2"))
print(q("select city, hour_band, count(*) n, round(avg(cm_full),1) cmf, round(avg(cm_variable),1) cmv from order_econ where post_launch and hour_band in ('Night 00-04','Day 06-22') group by all order by 1,2"))
print(q("select experiment_group, count(*) n, round(avg(gmv),1) aov, round(avg(delivery_fee),1) fee, round(avg(discount),1) disc, round(avg(refund_gmv),1) ref, round(avg(net_revenue),1) nr, round(avg(cm_variable),1) cmv, round(avg(cm_full),1) cmf from order_econ where post_launch and is_night group by 1"))
print(q("select is_night, avg((refund_gmv>0)::int) refrate, avg(on_time::int) ot, avg(delivered_minutes) dm from order_econ where post_launch group by 1"))
