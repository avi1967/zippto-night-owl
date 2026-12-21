import duckdb, pandas as pd, numpy as np
from scipy import stats
con=duckdb.connect(); con.execute(open('clean.sql').read())
q=lambda s:con.execute(s).df()
print(q("SELECT (SELECT count(*) FROM raw) raw,(SELECT count(*) FROM dedup) dedup,(SELECT count(*) FROM valid) valid,(SELECT count(*) FROM dedup WHERE is_test) test_u,(SELECT count(*) FROM raw WHERE is_test) test_raw,(SELECT count(*) FROM valid WHERE status='CANCELLED') canc,(SELECT count(*) FROM valid WHERE status='REFUNDED') refd,(SELECT count(*) FROM raw WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')) badcity").to_string())
rows=[]
for block in open('questions.sql').read().split('-- ')[1:]:
    name,sql=block.split('\n',1); a=q(sql.strip().rstrip(';')); print(name,a.to_dict('records'))
    rows.append((name,a.to_csv(index=False).strip().replace('\n','<br>'),' '.join(sql.split())))
open('answers.md','w').write('# Answer table\n\nDefinitions and cleaning: see clean.sql.\n\n| Q | Answer (CSV) | Query |\n|---|---|---|\n'+''.join(f'| {n} | {a} | `{s}` |\n' for n,a,s in rows))
o=q("SELECT * FROM o")
o['band']=pd.cut(o.hr,[-1,3,5,11,16,21,23],labels=['00-04 night','04-06','06-12','12-17','17-22','22-24']).astype(str)
p=o[o.post]
cols=['gmv','discount','net_revenue','rider','packaging','store_alloc','cm']
print(p.groupby('band')[cols].mean().round(2).to_string()); print(p.groupby(['city','is_night'])[cols].mean().round(2).to_string())
print(p.groupby(['is_night','grp'])[cols].mean().round(2).to_string())
n=p[p.is_night]; print('night tot cm',n.cm.sum(),'pre-store',(n.cm+n.store_alloc).sum(),'refunds',n.refund.sum(),'cm less refunded margin',(n.cm-.22*n.refund).mean(),'full refund',(n.cm-n.refund).mean(),len(n))
# experiment
e=pd.read_csv('data/experiment_assignment.csv').merge(pd.read_csv('data/customers.csv'),on='customer_id')
o['v']=o.net_revenue-o.rider-o.packaging
def agg(d,pre):
    g=d.groupby('customer_id'); return pd.DataFrame({pre+'orders':g.size(),pre+'gmv':g.gmv.sum(),pre+'cm':g.v.sum()})
for name,d in [('n_',o[o.post&o.is_night]),('d_',o[o.post&~o.is_night]),('a_',o[o.post]),('pre_',o[~o.post])]:
    e=e.join(agg(d,name),on='customer_id')
e=e.fillna({c:0 for c in e.columns if c.endswith(('orders','gmv','cm'))})
e['conv']=(e.n_orders>0)*1.0
T=e[e.experiment_group=='free_delivery'];C=e[e.experiment_group=='control']
res=[]
def add(name,t,c):
    d=t.mean()-c.mean(); se=np.sqrt(t.var()/len(t)+c.var()/len(c))
    res.append((name,c.mean(),t.mean(),d,d-1.96*se,d+1.96*se,100*d/abs(c.mean()),2*stats.norm.sf(abs(d/se))))
for m in ['pre_orders','pre_gmv','conv','n_orders','d_orders','a_orders','n_cm','d_cm','a_cm']: add(m,T[m],C[m])
def ratio(x,num,den):
    R=x[num].sum()/x[den].sum(); return R+(x[num]-R*x[den])/x[den].mean()  # delta method
add('night_aov',ratio(T,'n_gmv','n_orders'),ratio(C,'n_gmv','n_orders'))
add('night_cm_per_order',ratio(T,'n_cm','n_orders'),ratio(C,'n_cm','n_orders'))
R=pd.DataFrame(res,columns=['metric','control','free','diff','lo','hi','lift_pct','p']); R.to_csv('data/experiment_results.csv',index=False); print(R.to_string())
print('SRM p',stats.chisquare([len(T),len(C)]).pvalue,'city p',stats.chi2_contingency(pd.crosstab(e.city,e.experiment_group)).pvalue,
 'signup KS p',stats.ks_2samp(pd.to_datetime(T.signup_date).astype('int64'),pd.to_datetime(C.signup_date).astype('int64')).pvalue,(pd.to_datetime(e.signup_date)>='2026-09-28').sum())
o['week']=((o.ts-pd.Timestamp('2026-08-03')).dt.days//7)+1
w=o[o.post&o.is_night].groupby(['week','grp']).size().unstack()
w['free']=w.free_delivery/len(T);w['ctl']=w.control/len(C);w['lift']=100*(w.free/w.ctl-1)
w['se']=100*(w.free/w.ctl)*np.sqrt(1/w.free_delivery+1/w.control);print(w.round(4).to_string()); w.reset_index().to_csv('data/weekly_lift.csv',index=False)
s=stats.linregress(w.index,w.lift);print('slope',s.slope,s.pvalue)
# bonus: day behaviour, adopters vs not (observational diff-in-diff)
e['pw']=e.pre_orders/8; e['qw']=e.d_orders/8
print('did',e.groupby('conv')[['pw','qw']].mean())
# bonus: forecast
day=o[o.post&o.is_night].groupby(o.ts.dt.normalize()).size().asfreq('D',fill_value=0)
X=lambda i:np.column_stack([np.eye(7)[i.dayofweek],(i-day.index[0]).days])
fit=lambda s:np.linalg.lstsq(X(s.index),s.values,rcond=None)[0]
bt=X(day.index[-14:])@fit(day[:-14]); mape=np.mean(np.abs(bt/day[-14:]-1))*100
naive=np.mean(np.abs(day[-21:-14].mean()/day[-14:]-1))*100
# final model: weekday average of the last 28 days (the linear trend lost to a naive baseline)
prof=lambda s,i:s[-28:].groupby(s[-28:].index.dayofweek).mean().reindex(i.dayofweek).values
print('weekday-avg backtest mape',np.mean(np.abs(prof(day[:-14],day.index[-14:])/day[-14:]-1))*100)
fi=pd.date_range(day.index[-1]+pd.Timedelta('1D'),periods=28);fc=prof(day,fi)
sd=np.std(day[-28:].values-prof(day,day.index[-28:]))
F=pd.DataFrame({'date':fi,'forecast':fc,'lo':fc-1.96*sd,'hi':fc+1.96*sd});F.to_csv('data/forecast.csv',index=False)
print('mape',mape,naive,F.groupby(np.arange(28)//7).forecast.sum(),day.resample('W').sum())
o['store_alloc']=o.store_alloc.astype('float32')
o.drop(columns=['v']).to_parquet('data/orders_clean.parquet',index=False,compression='zstd')

# scenario: everyone pays the night fee (control behaviour scaled to all users), 56 nights
sc=q("SELECT c.city, count(*) n, sum(o.net_revenue-o.rider-o.packaging) v, any_value(s.cost) store FROM o JOIN store_cost s USING(city) JOIN (SELECT DISTINCT city FROM store_cost) c USING(city) WHERE post AND is_night AND grp='control' GROUP BY 1")
sc['net_if_all_pay']=sc.v*len(e)/len(C)-sc.store; print(sc.to_string())
