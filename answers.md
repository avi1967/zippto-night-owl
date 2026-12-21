# Answer table

Definitions and cleaning: see clean.sql.

| Q | Answer (CSV) | Query |
|---|---|---|
| Q1 | delivered_orders<br>316981 | `SELECT count(*) delivered_orders FROM o;` |
| Q2 | city,net_gmv<br>Bengaluru,32123771.74<br>Mumbai,29164027.49<br>Gurugram,17017372.66<br>Hyderabad,16815852.52 | `SELECT city, round(sum(gmv-refund),2) net_gmv FROM o WHERE post GROUP BY 1 ORDER BY 2 DESC;` |
| Q3 | night_share_pct<br>16.89 | `SELECT round(100*avg(is_night::INT),3) night_share_pct FROM o WHERE post;` |
| Q4 | is_night,aov<br>True,475.08<br>False,575.3 | `SELECT is_night, round(avg(gmv),2) aov FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;` |
| Q5 | is_night,on_time_pct<br>True,80.312<br>False,66.584 | `SELECT is_night, round(100*avg(on_time::INT),3) on_time_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;` |
| Q6 | is_night,cm_per_order<br>True,-21.52<br>False,97.17 | `SELECT is_night, round(sum(cm)/count(*),2) cm_per_order FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;` |
| Q7 | city,night_cm_per_order<br>Hyderabad,-52.14<br>Gurugram,-50.65<br>Mumbai,-9.41<br>Bengaluru,-1.77 | `SELECT city, round(avg(cm),2) night_cm_per_order FROM o WHERE post AND is_night GROUP BY 1 ORDER BY 2;` |
| Q8 | repeat_pct,night_customers<br>85.716,8968 | `SELECT round(100*avg((n>=2)::INT),3) repeat_pct, count(*) night_customers FROM (SELECT customer_id,count(*) n FROM o WHERE post AND is_night GROUP BY 1);` |
| Q9 | is_night,refund_pct<br>True,2.719<br>False,1.81 | `SELECT is_night, round(100*sum(refund)/sum(gmv),3) refund_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;` |
| Q10 | duplicates_removed<br>3702 | `SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicates_removed;` |
| Q11 | utc_rows<br>102224 | `SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';` |
| Q12 | grp,orders,users,per_user,lift_vs_lower_pct<br>control,13589,20902,0.6501,0.0<br>free_delivery,15754,21098,0.7467,14.85 | `WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1), n AS (SELECT grp, count(*) orders FROM o WHERE post AND is_night GROUP BY 1), x AS (SELECT grp, orders, users, orders*1.0/users per_user FROM n JOIN a USING(grp)) SELECT grp, orders, users, round(per_user,4) per_user, round(100*(per_user/min(per_user) OVER()-1),2) lift_vs_lower_pct FROM x ORDER BY grp;` |
