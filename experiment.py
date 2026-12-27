"""Assignment-level inference. Run after build.py."""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

db=sqlite3.connect('data/zippto.sqlite')
d=pd.read_sql_query('SELECT customer_id,week,band,gmv,cm,fixed FROM delivered',db)
u=pd.read_csv('data/users.csv').set_index('customer_id')
free=u.experiment_group.eq('free_delivery')
n=d[d.band=='Night']
day=d[(d.week>0)&(d.band=='Day')]
pre=d[d.week<=0]
def totals(x):
    g=x.groupby('customer_id')
    return g[['gmv','cm','fixed']].sum().assign(orders=g.size()).reindex(u.index,fill_value=0)
N,D,B=map(totals,[n,day,pre])
one=pd.Series(1.,index=u.index)
def compare(name,y,x=one):
    # Ratio of sums. Each user's residual is one independent contribution.
    def arm(mask):
        a,b=y[mask].astype(float),x[mask].astype(float)
        m=a.sum()/b.sum()
        return m, ((a-m*b)/b.mean()).var(ddof=1)/len(a)
    c,vc=arm(~free)
    f,vf=arm(free)
    diff=f-c
    se=np.sqrt(vc+vf)
    return dict(metric=name,control=c,free=f,diff=diff,lo=diff-1.96*se,hi=diff+1.96*se,
                p=2*stats.norm.sf(abs(diff/se)))
results=[compare('Conversion (pp)',100*(N.orders>0)),
         compare('Orders / assigned',N.orders),
         compare('Orders / buyer',N.orders,N.orders>0),
         compare('AOV (INR)',N.gmv,N.orders),
         compare('CM / order (INR)',N.cm,N.orders),
         compare('CM / assigned (INR)',N.cm),
         compare('Variable CM / assigned',N.cm+N.fixed),
         compare('Day orders / assigned',D.orders),
         compare('All CM / assigned',D.cm+N.cm),
         compare('All variable CM / assigned',D.cm+N.cm+N.fixed),
         compare('2+ nights orders (pp)',100*(N.orders>=2))]
lift=compare('Relative orders lift (%)',N.orders)
f,c=lift['free'],lift['control']
se=np.sqrt(sum(N.orders[m].var()/m.sum()/N.orders[m].mean()**2 for m in (free,~free)))
lift.update(diff=100*(f/c-1),lo=100*(f/c*np.exp(-1.96*se)-1),hi=100*(f/c*np.exp(1.96*se)-1))
results.append(lift)
w=pd.crosstab(n.customer_id,n.week).reindex(u.index,fill_value=0)
wk=[compare(str(i),w[i]) for i in range(1,9)]
for row in wk:
    row['lift_pct']=100*(row['free']/row['control']-1)
early=w.iloc[:,:2].mean(axis=1)
late=w.iloc[:,2:].mean(axis=1)
results.extend([compare('W1-2 weekly',early),compare('W3-8 weekly',late),
                compare('Late minus early',late-early)])
balance=[]
for name,y in [('Prior orders',B.orders),('Prior GMV',B.gmv),
               ('Signup age (days)',(pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days),
               *[(city,u.city.eq(city)*1.) for city in sorted(u.city.unique())]]:
    t=compare(name,y)
    t['smd']=t['diff']/np.sqrt((y[free].var()+y[~free].var())/2)
    balance.append(t)
print('SRM',stats.chisquare([free.sum(),(~free).sum()]))
print('city',stats.chi2_contingency(pd.crosstab(free,u.city))[:2])
cohorts=[]
for name,m in [('Night buyer',N.orders>0),('No night purchase',N.orders==0)]:
    cohorts.append(dict(cohort=name,users=m.sum(),before=B.orders[m].mean(),after=D.orders[m].mean(),
                        change=(D.orders[m]-B.orders[m]).mean()))
# Fixed policy and footprint. Compare simple models with expanding-origin 1-step validation.
v=w.sum().values
models={'last':1,'last two':2,'last four':4,'all':8}
back=[]
for model,h in models.items():
    errors=[v[t]-v[:t][-h:].mean() for t in range(4,8)]
    back.append(dict(model=model,mae=np.mean(np.abs(errors)),forecast=v[-h:].mean()))
best=min(back,key=lambda a:a['mae'])
h=models[best['model']]
# A four-week level is a stabilizing scenario even when the last week wins on four folds.
fc=[]
for i,date in enumerate(pd.date_range('2026-11-23',periods=4,freq='7D')):
    fc.append(dict(week=9+i,starting=str(date.date()),orders=round(best['forecast']),low=int(v[-4:].min()),high=int(v[-4:].max())))
for name,rows in [('balance',balance),('effects',results),('weekly',wk),('cohorts',cohorts),('backtest',back),('forecast',fc)]:
    df=pd.DataFrame(rows)
    print(df.to_string(index=False))
    df.to_csv(name+'.csv',index=False,float_format='%.10g')


# HC1 regression adjustment for the small signup-age imbalance.
age=(pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days
X=np.column_stack([one,free,age,B.orders,B.gmv,pd.get_dummies(u.city,drop_first=True)]).astype(float)
inv=np.linalg.inv(X.T@X)
beta=inv@X.T@N.orders.values
res=N.orders.values-X@beta
cov=inv@(X.T@(res[:,None]**2*X))@inv*len(X)/(len(X)-X.shape[1])
se=np.sqrt(cov[1,1])
print('Adjusted ITT',beta[1],beta[1]-1.96*se,beta[1]+1.96*se)
