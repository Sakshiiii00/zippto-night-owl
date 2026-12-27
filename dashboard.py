"""Build a self-contained dashboard with aggregate cells only."""
from pathlib import Path
import sqlite3,json,itertools
import pandas as pd

db=sqlite3.connect('data/zippto.sqlite')
d=pd.read_sql_query('SELECT city,store_id,week,hour,band,experiment_group,customer_id,gmv,discount,delivery_fee,refund,revenue,pack,rider,fixed,cm,ontime FROM launch',db)
d['arm']=d.experiment_group.map({'free_delivery':'Free delivery','control':'Control'})
d['slot']=d.hour.map(lambda x:f'{x:02d}:00')
d['wk']='W'+d.week.astype(str)
dims=['city','store_id','wk','arm','slot']
values=['gmv','discount','delivery_fee','refund','revenue','pack','rider','fixed','cm','ontime']
g=d.groupby(dims)
cells=g[values].sum().round(6).assign(n=g.size()).reset_index()
# Distinct counts cannot be summed. Recompute buyer and repeater counts at
# every selectable level so there is no need to ship individual histories.
counts={}
for location,w,a,h in itertools.product(['city','store_id',None],['wk',None],['arm',None],['band','slot',None]):
    cols=[x for x in (location,w,a,h) if x]
    group=d.groupby(cols+['customer_id']).size().rename('n').reset_index()
    group['repeat']=group.n.ge(2)
    if not cols:
        counts['All|All|All|All']=[len(group),int(group.repeat.sum())]
        continue
    agg=group.groupby(cols).agg(buyers=('n','size'),repeats=('repeat','sum')).reset_index()
    for row in agg.to_dict('records'):
        counts['|'.join(row.get(k,'All') for k in (location,w,a,h))]=[row['buyers'],row['repeats']]
assert counts['All|All|All|Night']==[8968,7687]
assert cells.n.sum()==173726 and abs(cells.fixed.sum()-2060800)<.01
def file(name):
    return pd.read_csv(name+'.csv').to_dict('records')
payload={'cols':list(cells.columns),'cells':cells.values.tolist(),'buyers':counts,'forecast':file('forecast'),'effects':file('effects'),'weekly':file('weekly')}
html=Path('template.html').read_text(encoding='utf-8').replace('/*DATA*/null',json.dumps(payload,separators=(',',':')))
Path('index.html').write_text(html,encoding='utf-8')

