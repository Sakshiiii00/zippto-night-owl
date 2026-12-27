# Zippto | Answer table
Run against data/zippto.sqlite from build.py. All amounts in INR.

| Question | Answer | SQLite query |
|---|---|---|
| 1 Delivered orders, all 16 weeks | delivered=316981 | `SELECT COUNT(*) AS delivered FROM delivered;` |
| 2 Net GMV by city (INR), ranked | rank=1, city=Bengaluru, net_gmv=32123771.74<br>rank=2, city=Mumbai, net_gmv=29164027.49<br>rank=3, city=Gurugram, net_gmv=17017372.66<br>rank=4, city=Hyderabad, net_gmv=16815852.52 | `SELECT RANK() OVER (ORDER BY SUM(gmv-refund) DESC) AS rank, city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM launch GROUP BY city ORDER BY rank;` |
| 3 Night share (%) | night_pct=16.8904 | `SELECT ROUND(100.0*AVG(band='Night'),4) AS night_pct FROM launch;` |
| 4 Average order value (INR) | band=Night, aov=475.08<br>band=Day, aov=575.3 | `SELECT band, ROUND(AVG(gmv),2) AS aov FROM launch GROUP BY band ORDER BY band DESC;` |
| 5 On time (%) | band=Night, on_time_pct=80.3122<br>band=Day, on_time_pct=66.584 | `SELECT band, ROUND(100.0*AVG(delivered_minutes<=promised_minutes),4) AS on_time_pct FROM launch GROUP BY band ORDER BY band DESC;` |
| 6 Contribution per order including all scheduled nights (INR) | band=Night, cm_per_order=-21.52<br>band=Day, cm_per_order=97.17 | `SELECT band, ROUND((SUM(revenue-rider-pack) - CASE WHEN band='Night' THEN (SELECT SUM(cost) FROM calendar) ELSE 0 END) /COUNT(*),2) AS cm_per_order FROM launch GROUP BY band ORDER BY band DESC;` |
| 7 Lowest night contribution per order (INR) | city=Hyderabad, cm_per_order=-52.14 | `WITH fixed AS (SELECT city,SUM(cost) AS cost FROM calendar GROUP BY city) SELECT city, ROUND((SUM(revenue-rider-pack)-MAX(cost))/COUNT(*),2) AS cm_per_order FROM launch JOIN fixed USING(city) WHERE band='Night' GROUP BY city ORDER BY cm_per_order LIMIT 1;` |
| 8 Night customers who repeated (%) | repeaters=7687, buyers=8968, repeat_pct=85.7159 | `WITH buyers AS (SELECT customer_id, COUNT(*) AS n FROM launch WHERE band='Night' GROUP BY customer_id) SELECT SUM(n>=2) AS repeaters, COUNT(*) AS buyers, ROUND(100.0*AVG(n>=2),4) AS repeat_pct FROM buyers;` |
| 9 Refunded GMV as a share of GMV (%) | band=Night, refund_pct=2.7188<br>band=Day, refund_pct=1.8104 | `SELECT band, ROUND(100.0*SUM(refund)/SUM(gmv),4) AS refund_pct FROM launch GROUP BY band ORDER BY band DESC;` |
| 10 Duplicate rows removed across all statuses | duplicates=3702 | `SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicates FROM raw;` |
| 11 UTC rows before any exclusion | utc_rows=102224 | `SELECT COUNT(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';` |
| 12 Night orders per assigned user and lift | free=0.746706, control=0.650129, lift_pct=14.855 | `WITH users AS ( SELECT a.customer_id,a.experiment_group,COUNT(l.order_id) AS n FROM assignment a LEFT JOIN launch l ON l.customer_id=a.customer_id AND l.band='Night' GROUP BY a.customer_id,a.experiment_group ), rates AS ( SELECT AVG(n) FILTER (WHERE experiment_group='free_delivery') AS f, AVG(n) FILTER (WHERE experiment_group='control') AS c FROM users) SELECT ROUND(f,6) AS free, ROUND(c,6) AS control, ROUND(100*(f/c-1),4) AS lift_pct FROM rates;` |
