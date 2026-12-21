CREATE TABLE raw AS SELECT * FROM read_csv('data/orders.csv.gz', header=true, types={'created_at':'VARCHAR'});
CREATE TABLE typed AS SELECT * EXCLUDE(city,created_at),
 CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
  WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
  WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
 -- 'Z' rows are UTC: shift to IST
 CAST(replace(rtrim(created_at,'Z'),'T',' ') AS TIMESTAMP) + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
 FROM raw;
CREATE TABLE dedup AS SELECT * FROM typed QUALIFY row_number() OVER (PARTITION BY order_id,status ORDER BY source_system)=1;
CREATE TABLE valid AS SELECT * FROM dedup WHERE NOT is_test;
CREATE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund FROM valid WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE costs AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv');
CREATE TABLE base AS SELECT v.order_id,v.customer_id,v.store_id,v.city,v.ts,v.gmv,v.discount,v.delivery_fee,
 hour(v.ts) hr, hour(v.ts)<4 is_night, v.ts>=TIMESTAMP '2026-09-28' post,
 v.delivered_minutes<=v.promised_minutes on_time, coalesce(r.refund,0) refund,
 0.22*(v.gmv-v.discount)+v.delivery_fee net_revenue, c.rider_cost_per_order rider, 7.0 packaging,
 coalesce(e.experiment_group,'unassigned') grp
 FROM valid v JOIN costs c ON c.hour=hour(v.ts) LEFT JOIN refunds r USING(order_id)
 LEFT JOIN read_csv('data/experiment_assignment.csv') e USING(customer_id) WHERE v.status='DELIVERED';
-- fixed night cost: every night-enabled store x every night since launch, spread over the city's night orders
CREATE TABLE store_cost AS SELECT city, count(*)*2300.0*(SELECT date_diff('day',DATE '2026-09-28',max(ts)::DATE)+1 FROM base) cost
 FROM read_csv('data/stores.csv') WHERE night_enabled GROUP BY 1;
CREATE TABLE o AS SELECT b.*, CASE WHEN is_night AND post THEN s.cost/count(*) FILTER (is_night AND post) OVER (PARTITION BY b.city) ELSE 0 END store_alloc
 FROM base b JOIN store_cost s USING(city);
ALTER TABLE o ADD COLUMN cm DOUBLE; UPDATE o SET cm=net_revenue-rider-packaging-store_alloc;
