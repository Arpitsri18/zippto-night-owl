import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB
import duckdb, re, pathlib, pandas as pd
con=duckdb.connect(str(DB),read_only=True)
txt=''.join((ROOT/f).read_text() for f in ['sql/03_questions.sql','sql/04_extra_analysis.sql']).replace('${RAW}',str(RAW).replace(chr(92),'/'))
parts=re.split(r'^-- ([QX]\d+)\s+(.*)$',txt,flags=re.M)
pd.set_option('display.width',250); pd.set_option('display.max_columns',30)
res=[]
for i in range(1,len(parts),3):
    q,title,sql=parts[i],parts[i+1],parts[i+2]
    sql=sql.strip(); df=con.sql(sql).df(); df.to_csv(str(ROOT/f'outputs/{q}.csv'),index=False)
    print('\n==',q,title); print(df.to_string(index=False) if len(df)<=30 else df.head(8).to_string(index=False))
