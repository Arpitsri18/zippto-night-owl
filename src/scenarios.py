import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB
import duckdb, pandas as pd, numpy as np
con=duckdb.connect(str(DB),read_only=True)
# Steady-state scenario: everyone pays Rs25 night fee, volume = control arm's rate (scaled x2.009 to all 42,000 customers), fixed cost 4 stores x 56 nights x 2300 per city
d=con.sql("""select city, count(*) n, avg(cm_variable) cmv, avg(gmv) aov from order_econ where is_night and experiment_group='control' and post_launch group by 1""").df()
scale=42000/20902; d['orders_8wk']=d.n*scale; d['store_cost']=4*56*2300; d['cm_before_store']=d.orders_8wk*d.cmv; d['net_8wk']=d.cm_before_store-d.store_cost
d['orders_per_store_night']=d.orders_8wk/(4*56); d['breakeven_orders']=2300/d.cmv; d['net_per_order']=d.net_8wk/d.orders_8wk
d=d.round(1); print(d.to_string()); d.to_csv('outputs/scenario_control_pricing_by_city.csv',index=False)
print('all 4 cities net',d.net_8wk.sum(),' BEN+MUM',d[d.city.isin(['Bengaluru','Mumbai'])].net_8wk.sum())
# sensitivity: actual status quo net, and with cancelled orders carrying rider+packaging cost, and refunds not reversing margin
a=con.sql("select sum(cm_full) from order_econ where is_night").df().iloc[0,0]; print('status quo night net',a)
c=con.sql("select count(*) from orders_clean where is_night and status='CANCELLED'").df().iloc[0,0]; print('cancelled night orders',c, 'extra cost if rider+pack incurred',c*(58+7))
