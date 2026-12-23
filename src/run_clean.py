import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB, check_raw_files
import duckdb, sys, os, pathlib
check_raw_files(); RAW=str(sys.argv[1] if len(sys.argv)>1 else RAW); con=duckdb.connect(str(DB))
sql=(ROOT/'sql/01_clean.sql').read_text().replace('${RAW}',RAW)
con.execute(sql)
print(con.sql("select * from dq_log").df().to_string())
print(con.sql("select status,count(*),sum(refund_gmv>0) from orders_clean group by 1").df())
print(con.sql("select count(*), count(distinct order_id) from orders_clean").df())
con.sql("select * from dq_log").df().to_csv(ROOT/'outputs/dq_log.csv',index=False)   # M1 counts, committed as evidence
