import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import ROOT, RAW, DB
import duckdb, numpy as np, pandas as pd, json
from scipy import stats
con=duckdb.connect(str(DB),read_only=True)
out={}
cust=con.sql("""
with a as (select e.customer_id, e.experiment_group g, c.city, c.signup_date from read_csv_auto('@RAW@/experiment_assignment.csv') e join read_csv_auto('@RAW@/customers.csv') c using(customer_id)),
post as (select customer_id,
   sum(is_night::int) n_night, sum((not is_night)::int) n_day, count(*) n_all,
   sum(case when is_night then gmv else 0 end) night_gmv,
   sum(case when is_night then cm_variable else 0 end) night_cmv,
   sum(case when not is_night then cm_variable else 0 end) day_cmv,
   sum(case when is_night then cm_full else 0 end) night_cmf,
   sum(case when is_night then net_revenue else 0 end) night_nr,
   sum(case when is_night then delivery_fee else 0 end) night_fee
 from order_econ where post_launch group by 1),
pre as (select customer_id, count(*) pre_n, sum(gmv) pre_gmv, sum((hr>=22 or hr<6)::int) pre_late from order_econ where not post_launch group by 1)
select a.*, coalesce(p.n_night,0) n_night, coalesce(p.n_day,0) n_day, coalesce(p.n_all,0) n_all, coalesce(p.night_gmv,0) night_gmv,
 coalesce(p.night_cmv,0) night_cmv, coalesce(p.day_cmv,0) day_cmv, coalesce(p.night_cmf,0) night_cmf, coalesce(p.night_nr,0) night_nr,
 coalesce(q.pre_n,0) pre_n, coalesce(q.pre_gmv,0) pre_gmv
from a left join post p using(customer_id) left join pre q using(customer_id)""".replace("@RAW@",RAW.as_posix())).df()
cust['t']=(cust.g=='free_delivery').astype(int)
cust['conv']=(cust.n_night>0).astype(int); cust['tot_cmv']=cust.night_cmv+cust.day_cmv
cust['any_post']=(cust.n_all>0).astype(int)
cust.to_csv('outputs/customer_level_experiment.csv',index=False)
T=cust[cust.t==1]; C=cust[cust.t==0]
# ---- randomisation checks
rc={}
n1,n0=len(T),len(C); chi=stats.chisquare([n1,n0]); rc['srm_p']=chi.pvalue; rc['n_treat']=n1; rc['n_ctrl']=n0
rc['city_chi2_p']=stats.chi2_contingency(pd.crosstab(cust.city,cust.t))[1]
for v in ['pre_n','pre_gmv']:
    rc[v+'_means']=(float(T[v].mean()),float(C[v].mean())); rc[v+'_p']=stats.ttest_ind(T[v],C[v],equal_var=False).pvalue
sd=pd.to_datetime(cust.signup_date); rc['signup_days_p']=stats.ttest_ind(sd[cust.t==1].astype('int64'),sd[cust.t==0].astype('int64'),equal_var=False).pvalue
out['randomisation']=rc
# ---- effects
def diff_means(col, label):
    a,b=T[col].values,C[col].values; d=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    p=stats.ttest_ind(a,b,equal_var=False).pvalue
    return dict(metric=label,treat=a.mean(),control=b.mean(),diff=d,rel=d/b.mean() if b.mean() else np.nan,ci_lo=d-1.96*se,ci_hi=d+1.96*se,p=p)
rows=[]
# conversion (proportion): z-test
p1,p0=T.conv.mean(),C.conv.mean(); se=np.sqrt(p1*(1-p1)/n1+p0*(1-p0)/n0); pp=(T.conv.sum()+C.conv.sum())/(n1+n0)
z=(p1-p0)/np.sqrt(pp*(1-pp)*(1/n1+1/n0))
rows.append(dict(metric='Night conversion (>=1 night order, 8 wks)',treat=p1,control=p0,diff=p1-p0,rel=(p1-p0)/p0,ci_lo=p1-p0-1.96*se,ci_hi=p1-p0+1.96*se,p=2*(1-stats.norm.cdf(abs(z)))))
for col,l in [('n_night','Night orders per customer'),('n_day','Day/other orders per customer (cannibalisation or halo)'),('n_all','All orders per customer'),
              ('night_gmv','Night GMV per customer (Rs)'),('night_cmv','Night variable CM per customer (Rs)'),('day_cmv','Day variable CM per customer (Rs)'),('tot_cmv','TOTAL variable CM per customer (Rs)')]:
    rows.append(diff_means(col,l))
# CUPED check on total orders & CM
for col,l in [('n_night','Night orders/cust (CUPED on pre orders)'),('tot_cmv','Total var CM/cust (CUPED on pre GMV)')]:
    x=cust.pre_n if col=='n_night' else cust.pre_gmv; th=np.cov(cust[col],x)[0,1]/x.var(); cust['_adj']=cust[col]-th*(x-x.mean())
    a,b=cust.loc[cust.t==1,'_adj'],cust.loc[cust.t==0,'_adj']; d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    rows.append(dict(metric=l,treat=a.mean(),control=b.mean(),diff=d,rel=d/b.mean(),ci_lo=d-1.96*se,ci_hi=d+1.96*se,p=2*(1-stats.norm.cdf(abs(d/se)))))
# signup date was imbalanced in the randomisation check, so adjust for it as well
sdays=(pd.to_datetime(cust.signup_date)-pd.Timestamp('2020-01-01')).dt.days
for col,l in [('n_night','Night orders/cust (adjusted for signup date)'),('tot_cmv','Total var CM/cust (adjusted for signup date)')]:
    th=np.cov(cust[col],sdays)[0,1]/sdays.var(); cust['_adj']=cust[col]-th*(sdays-sdays.mean())
    a,b=cust.loc[cust.t==1,'_adj'],cust.loc[cust.t==0,'_adj']; d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    rows.append(dict(metric=l,treat=a.mean(),control=b.mean(),diff=d,rel=d/b.mean(),ci_lo=d-1.96*se,ci_hi=d+1.96*se,p=2*(1-stats.norm.cdf(abs(d/se)))))
# AOV & margin per night ORDER among converters: cluster bootstrap
no=con.sql("select customer_id, experiment_group g, gmv, cm_variable, cm_full, net_revenue, delivery_fee, discount, (refund_gmv>0)::int refd, on_time::int on_time from order_econ where post_launch and is_night").df()
no['t']=(no.g=='free_delivery').astype(int)
def cluster_boot(col,B=1000,seed=7):
    rng=np.random.default_rng(seed); g=no.groupby('customer_id').agg(s=(col,'sum'),n=(col,'size'),t=('t','first'))
    S=g.s.values;N=g.n.values;Tt=g.t.values; res=[]
    # customers w/o orders don't matter for per-order ratios
    idx1=np.where(Tt==1)[0]; idx0=np.where(Tt==0)[0]
    for _ in range(B):
        i1=rng.choice(idx1,len(idx1)); i0=rng.choice(idx0,len(idx0))
        res.append(S[i1].sum()/N[i1].sum()-S[i0].sum()/N[i0].sum())
    est=S[idx1].sum()/N[idx1].sum()-S[idx0].sum()/N[idx0].sum()
    return est,np.percentile(res,[2.5,97.5]),(S[idx1].sum()/N[idx1].sum(),S[idx0].sum()/N[idx0].sum()),2*min(np.mean(np.array(res)<=0),np.mean(np.array(res)>=0))
for col,l in [('gmv','Night AOV per order (Rs)'),('cm_variable','Night variable CM per order (Rs)'),('net_revenue','Night net revenue per order (Rs)'),('refd','Night refund incidence per order'),('on_time','Night on-time rate')]:
    est,ci,(a,b),p=cluster_boot(col); rows.append(dict(metric=l+' [cluster bootstrap]',treat=a,control=b,diff=est,rel=est/b,ci_lo=ci[0],ci_hi=ci[1],p=p))
eff=pd.DataFrame(rows); eff.to_csv('outputs/experiment_effects.csv',index=False)
# ---- novelty: weekly
w=con.sql("""select exp_week wk, experiment_group g, count(distinct customer_id) buyers, count(*) orders, sum(gmv) gmv, sum(cm_variable) cmv from order_econ where post_launch and is_night group by all""").df()
base=cust.groupby('g').size().to_dict()
w['cust']=w.g.map(base); w['conv']=w.buyers/w.cust; w['orders_per_100']=100*w.orders/w.cust; w['cmv_per_100']=100*w.cmv/w.cust
wk=w.pivot(index='wk',columns='g',values=['conv','orders_per_100','cmv_per_100']); wk.columns=[f'{a}_{b}' for a,b in wk.columns]
wk['conv_lift_pp']=100*(wk.conv_free_delivery-wk.conv_control)
wk['orders_lift_pct']=100*(wk.orders_per_100_free_delivery/wk.orders_per_100_control-1)
# weekly diff CI (two-proportion)
c_=cust.groupby('t').size()
def se_p(p,n): return np.sqrt(p*(1-p)/n)
wk['conv_lift_se_pp']=100*np.sqrt(se_p(wk.conv_free_delivery,c_[1])**2+se_p(wk.conv_control,c_[0])**2)
wk.to_csv('outputs/experiment_weekly.csv')
# trend test on weekly lift: customer-week panel regression of night order count on t, week, t*week (cluster by customer)
import statsmodels.formula.api as smf
cw=con.sql("select customer_id, exp_week wk, count(*) n from order_econ where post_launch and is_night group by all").df()
grid=pd.MultiIndex.from_product([cust.customer_id,range(8)],names=['customer_id','wk']).to_frame(index=False)
grid=grid.merge(cw,how='left',on=['customer_id','wk']).fillna({'n':0}).merge(cust[['customer_id','t']],on='customer_id')
grid['conv']=(grid.n>0).astype(int)
m=smf.ols('n ~ t*wk',grid).fit(cov_type='cluster',cov_kwds={'groups':grid.customer_id})
out['novelty_orders_slope']=dict(coef_t=float(m.params['t']),coef_t_wk=float(m.params['t:wk']),p_t_wk=float(m.pvalues['t:wk']),ci_t_wk=[float(x) for x in m.conf_int().loc['t:wk']])
m2=smf.ols('conv ~ t*wk',grid).fit(cov_type='cluster',cov_kwds={'groups':grid.customer_id})
out['novelty_conv_slope']=dict(coef_t=float(m2.params['t']),coef_t_wk=float(m2.params['t:wk']),p_t_wk=float(m2.pvalues['t:wk']),ci_t_wk=[float(x) for x in m2.conf_int().loc['t:wk']])
# first-half vs second-half
for nm,rng_ in [('weeks 0-3',range(0,4)),('weeks 4-7',range(4,8))]:
    g=grid[grid.wk.isin(rng_)].groupby('customer_id').agg(n=('n','sum'),t=('t','first'))
    a,b=g[g.t==1].n,g[g.t==0].n; d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); out['half_'+nm]=dict(diff=float(d),ci=[float(d-1.96*se),float(d+1.96*se)],ctrl=float(b.mean()),rel=float(d/b.mean()))
# store-night economics counterfactual
sn=con.sql("select count(*) from (select distinct store_id, order_date from order_econ where is_night)").fetchall()[0][0]
out['store_nights']=sn
no2=con.sql("select experiment_group g, count(*) n, avg(cm_variable) cmv, avg(delivery_fee) fee from order_econ where post_launch and is_night group by 1").df().set_index('g')
tot=no2.n.sum(); out['night_orders']=int(tot)
out['night_cm_var_total']=float(con.sql("select sum(cm_variable) from order_econ where is_night").fetchall()[0][0])
out['store_cost_total']=sn*2300.0
out['night_net_after_store']=out['night_cm_var_total']-out['store_cost_total']
# counterfactuals: everyone control-priced (fee 25) / everyone free
# per-customer-effects (ITT) scaled to the population
d=eff.set_index('metric')
out['orders_per_storenight']=tot/sn; out['breakeven_orders_per_storenight_actual']=2300/(out['night_cm_var_total']/tot)
for g in ['control','free_delivery']: out['breakeven_'+g]=2300/no2.loc[g,'cmv']
json.dump(out,open('outputs/experiment_summary.json','w'),indent=1,default=float)
pd.set_option('display.width',250); pd.set_option('display.max_columns',30); pd.set_option('display.float_format','{:.4f}'.format)
print(json.dumps(out,indent=1,default=float)); print(eff.to_string()); print(wk.to_string())
