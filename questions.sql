-- Q1
SELECT count(*) delivered_orders FROM o;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM o WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100*avg(is_night::INT),3) night_share_pct FROM o WHERE post;
-- Q4
SELECT is_night, round(avg(gmv),2) aov FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100*avg(on_time::INT),3) on_time_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q6
SELECT is_night, round(sum(cm)/count(*),2) cm_per_order FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q7
SELECT city, round(avg(cm),2) night_cm_per_order FROM o WHERE post AND is_night GROUP BY 1 ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),3) repeat_pct, count(*) night_customers FROM (SELECT customer_id,count(*) n FROM o WHERE post AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) refund_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicates_removed;
-- Q11
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp, count(*) orders FROM o WHERE post AND is_night GROUP BY 1),
x AS (SELECT grp, orders, users, orders*1.0/users per_user FROM n JOIN a USING(grp))
SELECT grp, orders, users, round(per_user,4) per_user, round(100*(per_user/min(per_user) OVER()-1),2) lift_vs_lower_pct FROM x ORDER BY grp;
