"""Rebuild the analysis from the public Zippto v1.1 archive. Run from the repo root."""
import hashlib, io, json, re, sqlite3, urllib.request, zipfile
from pathlib import Path
import pandas as pd
import numpy as np

URL = 'https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
START = pd.Timestamp('2026-09-28')
END = START + pd.Timedelta(weeks=8)
Path('data').mkdir(exist_ok=True)
path = Path('data/source.zip')
if not path.exists():
    urllib.request.urlretrieve(URL, path)
assert hashlib.sha256(path.read_bytes()).hexdigest() == '51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e'
z = zipfile.ZipFile(path)
def read(name):
    return pd.read_csv(io.BytesIO(z.read(name+'.csv')))
raw, users, stores, riders, assignment, rates = map(read, [
    'orders','customers','stores','riders','experiment_assignment','cost_rider_by_hour'])
costs = json.loads(z.read('cost_sheet.json'))
assert assignment.assigned_at.eq('2026-09-28').all()
assert users.customer_id.is_unique and assignment.customer_id.is_unique
assert set(users.customer_id)==set(assignment.customer_id)
assert stores.store_id.is_unique and riders.rider_id.is_unique
assert rates.hour.nunique()==len(rates)==24
utc = raw.created_at.str.endswith('Z')
assert (utc == raw.source_system.eq('legacy_pos')).all()
wall = pd.to_datetime(raw.created_at.str.rstrip('Z'),format='mixed',errors='raise')
ts = wall + pd.to_timedelta(utc.astype(int)*330,unit='m')
aliases = {'blr':'Bengaluru','bangalore':'Bengaluru','bombay':'Mumbai','gurgaon':'Gurugram','hyd':'Hyderabad'}
city = raw.city.str.strip().str.lower().map(aliases).fillna(raw.city.str.strip().str.title())
for dim,key in [(stores,'store_id'), (users,'customer_id'), (riders,'rider_id')]:
    assert city.eq(raw[key].map(dim.set_index(key).city))[~raw.is_test].all(),key
# Keep complete event IDs until AFTER deduplication. Refund IDs have a distinct suffix.
norm = raw.assign(city=city,ts=ts).drop(columns=['source_system','created_at'])
assert norm.drop_duplicates().order_id.is_unique, 'Conflicting records require review'
u = norm.drop_duplicates('order_id')
real = u.loc[~u.is_test]
r = real.loc[real.status=='REFUNDED'].copy()
assert r.order_id.str.endswith('-R').all() and r.gmv.lt(0).all()
r['parent'] = r.order_id.str[:-2]
d = real.loc[real.status=='DELIVERED'].copy()
assert r.parent.isin(d.order_id).all() and d.order_id.is_unique
d['refund'] = -d.order_id.map(r.groupby('parent').gmv.sum()).fillna(0.)
assert d.refund.between(0,d.gmv+1e-6).all()
assert d.delivered_minutes.notna().all() and d.ts.between(START-pd.Timedelta(weeks=8),END,inclusive='left').all()
d = d.merge(assignment[['customer_id','experiment_group']],on='customer_id',how='left',validate='m:1')
d['hour'] = d.ts.dt.hour
d['date'] = d.ts.dt.normalize()
d['week'] = (d.date-START).dt.days//7+1
d['band'] = np.where(d.hour<4,'Night','Day')
d['ontime'] = (d.delivered_minutes<=d.promised_minutes).astype(int)
d['rider'] = d.hour.map(rates.set_index('hour').rider_cost_per_order)
d['pack'] = costs['packaging_cost_per_order']
d['revenue'] = (d.gmv-d.discount)*costs['gross_margin_on_goods']+d.delivery_fee
assert not d[['experiment_group','rider','revenue']].isna().any().any()
night = d.loc[d.band=='Night']
assert night.week.ge(1).all()
assert (night.delivery_fee==np.where(night.experiment_group=='control',25,0)).all()
keys = ['store_id','date']
calendar = stores.loc[stores.night_enabled,['store_id','city']].merge(
    pd.DataFrame({'date':pd.date_range(START,END,inclusive='left')}),how='cross')
calendar['cost'] = costs['night_store_cost_per_store_per_night_inr']
calendar = calendar.join(night.groupby(keys).size().rename('orders'),on=keys).fillna({'orders':0})
assert calendar.orders.sum()==len(night)
# Charge each active store-night equally across its orders. Preserve any idle cost
# as an explicit calendar charge in Q6/7 and reconcile before exporting slices.
calendar['per_order'] = calendar.cost/calendar.orders.replace(0,np.nan)
d = d.join(calendar.set_index(keys).per_order,on=keys)
d['fixed'] = np.where(d.band=='Night',d.per_order,0.)
d['cm'] = d.revenue-d.rider-d.pack-d.fixed
d['cm_refunds'] = d.cm-d.refund*costs['gross_margin_on_goods']
idle = calendar.orders.eq(0)
assert np.isclose(d.fixed.sum()+calendar.loc[idle,'cost'].sum(),calendar.cost.sum())
assert not idle.any(), 'This snapshot has changed. Add idle debits to dashboard slices before export.'
post = d.loc[d.week>0].copy()
assert len(d)==316981 and len(night)==29343
audit = dict(raw=len(raw), utc=utc.sum(), cities=(raw.city!=city).sum(), spaces=(raw.city!=raw.city.str.strip()).sum(),
             changed_band=((wall.dt.hour<4)!=(ts.dt.hour<4)).sum(),
             changed_launch=((wall>=START)!=(ts>=START)).sum(),
             exact=raw.duplicated().sum(),duplicate=len(raw)-len(u), unique_events=len(u),
             test=u.is_test.sum(), real=len(real), cancelled=real.status.eq('CANCELLED').sum(),
             refunds=len(r), delivered=len(d), launched=len(post), enabled=stores.night_enabled.sum(),
             store_nights=len(calendar),empty=idle.sum(),fixed=calendar.cost.sum(),
             raw_tests=raw.is_test.sum(), raw_refunds=raw.status.eq('REFUNDED').sum(),
             blank_promo=raw.promo_code.isna().sum(), missing_eta=raw.delivered_minutes.isna().sum(),
             refund_cross_band=((r.ts.dt.hour<4)!=(r.parent.map(d.set_index('order_id').hour)<4)).sum())
print(audit)
Path('audit.json').write_text(json.dumps(audit,default=int,indent=2))
pd.crosstab(raw.city,city.rename('canonical')).to_csv('city_mapping.csv')
with sqlite3.connect('data/zippto.sqlite') as db:
    db.execute('DROP VIEW IF EXISTS launch')
    for name,frame in [('raw',raw),('delivered',d),('calendar',calendar),('assignment',assignment)]:
        frame.to_sql(name,db,index=False,if_exists='replace',chunksize=10000)
    db.execute('CREATE VIEW launch AS SELECT * FROM delivered WHERE week>0')
    answers=[]
    for q in re.split(r'(?m)^-- Q',Path('answers.sql').read_text())[1:]:
        title,sql=q.strip().split('\n',1)
        result=pd.read_sql_query(sql,db)
        print(title,result.to_string(index=False),sep='\n')
        answers.append([title,' / '.join(', '.join(f'{k}={v}' for k,v in row.items()) for row in result.to_dict('records')),sql])
pd.DataFrame(answers,columns=['Question','Answer','SQLite query']).to_csv('answers.csv',index=False)
md=['# Zippto | Answer table','Run against data/zippto.sqlite from build.py. All amounts in INR.','',
    '| Question | Answer | SQLite query |','|---|---|---|']
for q,a,s in answers:
    md.append('| '+q+' | '+a.replace(' / ','<br>')+' | '+chr(96)+' '.join(s.split())+chr(96)+' |')
Path('answers.md').write_text('\n'.join(md)+'\n')
def economics(frame,cols):
    g=frame.groupby(cols)
    t=g[['gmv','refund','discount','delivery_fee','revenue','rider','pack','fixed','cm','cm_refunds','ontime']].mean()
    t.insert(0,'orders',g.size())
    t['total_cm']=g.cm.sum()
    t['refund_rate']=g.refund.sum()/g.gmv.sum()
    return t
for cols in [['band'],['city','band'],['city','hour'],['week','band'],['experiment_group','band']]:
    e=economics(post,cols)
    e.to_csv('_'.join(cols)+'.csv',float_format='%.6f')
    if 'hour' not in cols: print(e.round(3).to_string())
users.merge(assignment,on='customer_id').to_csv('data/users.csv',index=False)

