import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB
import duckdb, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
con=duckdb.connect(str(DB),read_only=True)
B,O,INK,SEC='#257de0','#f47230','#191919','#666666'
plt.rcParams.update({'font.size':10,'axes.edgecolor':'#cccccc','axes.spines.top':False,'axes.spines.right':False,'text.color':INK,'axes.labelcolor':SEC,'xtick.color':SEC,'ytick.color':SEC})
cust=pd.read_csv('outputs/customer_level_experiment.csv'); res={}
# ---- Bonus 1: do night users order more by day?
cust['night_user']=cust.n_night>0
d=cust.groupby('night_user').agg(n=('customer_id','size'),pre_orders=('pre_n','mean'),post_day_orders=('n_day','mean'))
d['pre_per_wk']=d.pre_orders/8.0; d['post_day_per_wk']=d.post_day_orders/8.0   # pre window = 8 weeks (Aug3-Sep27)
print(d)
# diff-in-diff style: day orders per week pre vs post for later night users vs others, by arm
cust['pre_day_per_wk']=cust.pre_n/8.0; cust['post_day_per_wk']=cust.n_day/8.0
ctl=cust[cust.t==0]; trt=cust[cust.t==1]
for nm,g in [('control',ctl),('free',trt)]:
    for nu,gg in g.groupby('night_user'):
        print(nm,nu,len(gg),round(gg.pre_day_per_wk.mean(),3),round(gg.post_day_per_wk.mean(),3))
d.to_csv('outputs/bonus_night_users_day_orders.csv')
# ---- Bonus 2: 4-week forecast Nov 23 - Dec 20
daily=con.sql("select order_date d, experiment_group g, count(*) n from order_econ where is_night and post_launch group by all").df()
daily['d']=pd.to_datetime(daily.d); daily['wk']=((daily.d-pd.Timestamp('2026-09-28')).dt.days//7)
nc=cust.groupby('t').size(); N={'control':nc[0],'free_delivery':nc[1]}
wk=daily.groupby(['g','wk']).n.sum().unstack(0); wk['rate_c']=wk.control/N['control']; wk['rate_f']=wk.free_delivery/N['free_delivery']
lift=(wk.rate_f/wk.rate_c-1).values; w=np.arange(8)
f=lambda x,a,b,c:c+a*np.exp(-b*x); p,_=curve_fit(f,w,lift,p0=[.4,.5,0],maxfev=20000); print('lift fit a,b,c',p)
rc_base=wk.rate_c.iloc[2:].mean(); rc_sd=wk.rate_c.iloc[2:].std()
# dow factors from last 6 weeks, both arms combined
last=daily[daily.wk>=2].groupby(['wk','d']).n.sum().reset_index(); last['dow']=last.d.dt.dayofweek
dow=last.groupby('dow').n.mean(); dow=dow/dow.mean()
fut=pd.date_range('2026-11-23','2026-12-20'); rows=[]
for scen,(fee_free) in {'status_quo_mixed':None,'all_pay_Rs25':False,'all_free':True}.items():
    for dt in fut:
        wi=(dt-pd.Timestamp('2026-09-28')).days/7.0
        lf=max(f(np.floor(wi),*p),0)  # lift at forecast week
        rate_c=rc_base; rate_f=rc_base*(1+lf)
        if scen=='status_quo_mixed': wkly=N['control']*rate_c+N['free_delivery']*rate_f
        elif scen=='all_pay_Rs25': wkly=(N['control']+N['free_delivery'])*rate_c
        else: wkly=(N['control']+N['free_delivery'])*rate_f
        rows.append(dict(date=dt,scenario=scen,orders=wkly/7*dow[dt.dayofweek]*7/ (1) if False else wkly*dow[dt.dayofweek]/7))
fc=pd.DataFrame(rows)
# interval: +/- 1.96 * sd of weekly control rate scaled
sd_rel=rc_sd/rc_base; fc['lo']=fc.orders*(1-1.96*sd_rel); fc['hi']=fc.orders*(1+1.96*sd_rel)
fc.to_csv('outputs/bonus_forecast_daily.csv',index=False)
fw=fc.assign(wk=((fc.date-pd.Timestamp('2026-11-23')).dt.days//7+1)).groupby(['scenario','wk'])[['orders','lo','hi']].sum().round(0); fw.to_csv('outputs/bonus_forecast_weekly.csv'); print(fw)
# backtest: fit on weeks0-5 control-level approach, predict wk6-7 totals
act=daily.groupby('wk').n.sum()
print('actual weekly night orders',act.to_dict())
# ---- charts
hist=daily.groupby('d').n.sum()
fig,ax=plt.subplots(figsize=(7.5,3.2)); ax.plot(hist.index,hist.values,color=B,lw=1.2,label='actual (all night orders)')
for s,c,l in [('status_quo_mixed',O,'forecast: status quo'),('all_pay_Rs25','#00b894','forecast: everyone pays Rs25')]:
    x=fc[fc.scenario==s]; ax.plot(x.date,x.orders,color=c,lw=1.6,ls='--',label=l); 
    if s=='all_pay_Rs25': ax.fill_between(x.date,x.lo,x.hi,color=c,alpha=.15,lw=0)
ax.set_ylabel('night orders / day'); ax.legend(frameon=False,fontsize=8,loc='lower right'); ax.set_title('Night demand: actual and 4-week forecast',loc='left',fontsize=11)
plt.tight_layout(); plt.savefig('report/fig_forecast.png',dpi=160); plt.close()
ew=pd.read_csv('outputs/experiment_weekly.csv')
fig,ax=plt.subplots(figsize=(7.5,3.2)); ax.axhline(0,color='#999',lw=.8)
ax.errorbar(ew.wk,ew.orders_lift_pct,yerr=None,color=B,marker='o',lw=1.8,ms=5)
# 95% band for the plotted metric (lift in night orders per assigned user), delta method, zero-order users included
per=con.sql("select customer_id, exp_week wk, count(*) n from order_econ where post_launch and is_night group by all").df()
per=per.pivot(index='customer_id',columns='wk',values='n').reindex(cust.customer_id).fillna(0)
ci=[]
for k in range(8):
    a,b=per[k].values[cust.t.values==1],per[k].values[cust.t.values==0]
    ci.append(1.96*100*(a.mean()/b.mean())*np.sqrt(a.var(ddof=1)/len(a)/a.mean()**2+b.var(ddof=1)/len(b)/b.mean()**2))
ci=np.array(ci)
ax.fill_between(ew.wk,ew.orders_lift_pct-ci,ew.orders_lift_pct+ci,color=B,alpha=.15,lw=0)
ax.set_xlabel('weeks since launch'); ax.set_ylabel('free-delivery lift in night orders (%)'); ax.set_title('Novelty effect: the volume lift fades by week 7 (shaded: 95% CI)',loc='left',fontsize=11)
plt.tight_layout(); plt.savefig('report/fig_novelty.png',dpi=160); plt.close()
q5=pd.read_csv('outputs/X1.csv').set_index('hour_band')
fig,ax=plt.subplots(figsize=(7.5,3.4)); items=['net_revenue','rider','packaging','night_store','cm_per_order']; lab=['Net revenue','Rider','Packaging','Night store','Margin / order']
x=np.arange(5); w_=.38
for i,(b,c) in enumerate([('Day 06-22',B),('Night 00-04',O)]):
    v=[q5.loc[b,k]*(1 if k in('net_revenue','cm_per_order') else -1) for k in items]
    bars=ax.bar(x+(i-.5)*w_,v,w_-.04,color=c,label=b)
    for xx,vv in zip(x+(i-.5)*w_,v): ax.text(xx,vv+(4 if vv>=0 else -12),f'{vv:.0f}',ha='center',fontsize=8,color=INK)
ax.axhline(0,color='#999',lw=.8); ax.set_xticks(x); ax.set_xticklabels(lab); ax.set_ylabel('Rs per delivered order'); ax.legend(frameon=False); ax.set_title('Per-order economics: night loses money once store cost lands',loc='left',fontsize=11)
plt.tight_layout(); plt.savefig('report/fig_margin.png',dpi=160); plt.close()
