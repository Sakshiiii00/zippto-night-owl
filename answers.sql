-- Q1 Delivered orders, all 16 weeks
SELECT COUNT(*) AS delivered FROM delivered;
-- Q2 Net GMV by city (INR), ranked
SELECT RANK() OVER (ORDER BY SUM(gmv-refund) DESC) AS rank,
 city, ROUND(SUM(gmv-refund),2) AS net_gmv
FROM launch GROUP BY city ORDER BY rank;
-- Q3 Night share (%)
SELECT ROUND(100.0*AVG(band='Night'),4) AS night_pct FROM launch;
-- Q4 Average order value (INR)
SELECT band, ROUND(AVG(gmv),2) AS aov
FROM launch GROUP BY band ORDER BY band DESC;
-- Q5 On time (%)
SELECT band, ROUND(100.0*AVG(delivered_minutes<=promised_minutes),4) AS on_time_pct
FROM launch GROUP BY band ORDER BY band DESC;
-- Q6 Contribution per order including all scheduled nights (INR)
SELECT band, ROUND((SUM(revenue-rider-pack) -
 CASE WHEN band='Night' THEN (SELECT SUM(cost) FROM calendar) ELSE 0 END)
 /COUNT(*),2) AS cm_per_order FROM launch GROUP BY band ORDER BY band DESC;
-- Q7 Lowest night contribution per order (INR)
WITH fixed AS (SELECT city,SUM(cost) AS cost FROM calendar GROUP BY city)
SELECT city, ROUND((SUM(revenue-rider-pack)-MAX(cost))/COUNT(*),2) AS cm_per_order
FROM launch JOIN fixed USING(city) WHERE band='Night'
GROUP BY city ORDER BY cm_per_order LIMIT 1;
-- Q8 Night customers who repeated (%)
WITH buyers AS (SELECT customer_id, COUNT(*) AS n FROM launch
 WHERE band='Night' GROUP BY customer_id)
SELECT SUM(n>=2) AS repeaters, COUNT(*) AS buyers,
 ROUND(100.0*AVG(n>=2),4) AS repeat_pct FROM buyers;
-- Q9 Refunded GMV as a share of GMV (%)
SELECT band, ROUND(100.0*SUM(refund)/SUM(gmv),4) AS refund_pct
FROM launch GROUP BY band ORDER BY band DESC;
-- Q10 Duplicate rows removed across all statuses
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicates FROM raw;
-- Q11 UTC rows before any exclusion
SELECT COUNT(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user and lift
WITH users AS (
 SELECT a.customer_id,a.experiment_group,COUNT(l.order_id) AS n
 FROM assignment a LEFT JOIN launch l
 ON l.customer_id=a.customer_id AND l.band='Night'
 GROUP BY a.customer_id,a.experiment_group
), rates AS (
 SELECT AVG(n) FILTER (WHERE experiment_group='free_delivery') AS f,
 AVG(n) FILTER (WHERE experiment_group='control') AS c FROM users)
SELECT ROUND(f,6) AS free, ROUND(c,6) AS control,
 ROUND(100*(f/c-1),4) AS lift_pct FROM rates;
