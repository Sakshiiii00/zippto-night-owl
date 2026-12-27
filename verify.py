"""Independent audit from raw SQLite events. Standard library only."""
import csv,sqlite3
from pathlib import Path


db=sqlite3.connect('file:data/zippto.sqlite?mode=ro',uri=True)
db.executescript("""
CREATE TEMP TABLE canonical AS
 SELECT DISTINCT order_id,customer_id,store_id,status,gmv,discount,delivery_fee,
        delivered_minutes,promised_minutes,
        CASE WHEN source_system='legacy_pos' THEN datetime(created_at,'+330 minutes')
             ELSE datetime(created_at) END placed
 FROM raw WHERE is_test=0;
CREATE TEMP TABLE refunds AS
 SELECT substr(order_id,1,length(order_id)-2) id,-sum(gmv) refunded
 FROM canonical WHERE status='REFUNDED' GROUP BY id;
CREATE UNIQUE INDEX refund_key ON refunds(id);
CREATE TEMP TABLE check_orders AS
SELECT *, CAST(strftime('%H',placed) AS INTEGER) AS hr,
       coalesce(refunded,0) AS back
FROM canonical LEFT JOIN refunds ON order_id=id WHERE status='DELIVERED';
CREATE TEMP TABLE pilot AS SELECT *,hr<4 AS night,
 0.22*(gmv-discount)+delivery_fee-7-
 (CASE WHEN hr<4 THEN 58 WHEN hr<6 OR hr>=22 THEN 42 ELSE 34 END) AS variable
 FROM check_orders WHERE placed>='2026-09-28 00:00:00';
CREATE INDEX pilot_users ON pilot(customer_id,night);
CREATE INDEX pilot_stores ON pilot(store_id);
""")
def rows(sql):return db.execute(sql).fetchall()
assert rows('SELECT count(*),count(distinct order_id) FROM check_orders')==[(316981,316981)]
assert rows("SELECT count(*)-count(distinct order_id),sum(source_system='legacy_pos') FROM raw")==[(3702,102224)]
assert rows('SELECT city,round(sum(gmv-back),2) FROM pilot JOIN (SELECT DISTINCT store_id,city FROM calendar UNION SELECT DISTINCT store_id,city FROM delivered) USING(store_id) GROUP BY city ORDER BY 2 DESC')==[('Bengaluru',32123771.74),('Mumbai',29164027.49),('Gurugram',17017372.66),('Hyderabad',16815852.52)]
assert rows("""SELECT night,count(*),round(avg(gmv),2),round(100*avg(delivered_minutes<=promised_minutes),4),
 round(100*sum(back)/sum(gmv),4),round((sum(variable)-night*16*56*2300)/count(*),2)
 FROM pilot GROUP BY night""")==[(0,144383,575.30,66.584,1.8104,97.17),(1,29343,475.08,80.3122,2.7188,-21.52)]
assert rows('SELECT round(100*avg(night),4) FROM pilot')==[(16.8904,)]
assert rows("""SELECT substr(store_id,2,3),round((sum(variable)-4*56*2300)/count(*),2) cm
 FROM pilot WHERE night GROUP BY 1 ORDER BY cm LIMIT 1""")==[('HYD',-52.14)]
assert rows('SELECT count(*),sum(n>=2) FROM (SELECT customer_id,count(*) n FROM pilot WHERE night GROUP BY 1)')==[(8968,7687)]
assert rows("""SELECT experiment_group,count(distinct a.customer_id),count(p.order_id) FROM assignment a
 LEFT JOIN pilot p ON a.customer_id=p.customer_id AND p.night GROUP BY 1 ORDER BY 1""")==[('control',20902,13589),('free_delivery',21098,15754)]
assert round(100*((15754/21098)/(13589/20902)-1),4)==14.855
assert rows('SELECT count(*) FROM (SELECT store_id,date(placed) FROM pilot WHERE night GROUP BY 1,2 HAVING sum(variable)>=2300)')==[(141,)]
with open('answers.csv',encoding='utf8') as f:
    answers=list(csv.DictReader(f))
    assert len(answers)==12
    for answer in answers:
        cur=db.execute(answer['SQLite query'])
        result=' / '.join(', '.join(f'{col[0]}={v}' for col,v in zip(cur.description,row)) for row in cur)
        assert result==answer['Answer'],answer['Question']
assert 'customer_id' not in Path('index.html').read_text(encoding='utf8')
print('Independent raw-event reconciliation passed. All 12 answer rows match their SQL.')


