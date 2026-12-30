-- PostgreSQL queries for analysing an A/B test stored in a table:
-- experiment(user_id, date, "group", device, source, user_type, converted, revenue)

-- 1. Sample ratio check: counts per group
SELECT "group", COUNT(*) AS users, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM experiment GROUP BY "group";

-- 2. Conversion rate and revenue per user by group
SELECT "group", COUNT(*) AS users, SUM(converted) AS conversions,
       ROUND(AVG(converted)::numeric, 4) AS conv_rate, ROUND(AVG(revenue)::numeric, 2) AS revenue_per_user
FROM experiment GROUP BY "group";

-- 3. Conversion by device and group, with absolute lift (CTE + pivot with FILTER)
WITH rates AS (
    SELECT device, "group", AVG(converted) AS conv FROM experiment GROUP BY 1, 2
)
SELECT device,
       ROUND((MAX(conv) FILTER (WHERE "group" = 'control'))::numeric, 4) AS control,
       ROUND((MAX(conv) FILTER (WHERE "group" = 'variant'))::numeric, 4) AS variant,
       ROUND(100 * (MAX(conv) FILTER (WHERE "group" = 'variant') - MAX(conv) FILTER (WHERE "group" = 'control'))::numeric, 2) AS lift_pp
FROM rates GROUP BY device ORDER BY lift_pp DESC;

-- 4. Daily lift (look for a fading novelty effect)
SELECT date,
       ROUND(100 * (AVG(converted) FILTER (WHERE "group" = 'variant') - AVG(converted) FILTER (WHERE "group" = 'control'))::numeric, 2) AS lift_pp
FROM experiment GROUP BY date ORDER BY date;

-- 5. Cumulative users and conversions by day and group (window function)
SELECT date, "group",
       SUM(COUNT(*)) OVER (PARTITION BY "group" ORDER BY date) AS cum_users,
       SUM(SUM(converted)) OVER (PARTITION BY "group" ORDER BY date) AS cum_conversions
FROM experiment GROUP BY date, "group" ORDER BY date, "group";

-- 6. Is the traffic mix balanced across groups? (device share per group)
SELECT "group", device, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY "group"), 1) AS pct
FROM experiment GROUP BY 1, 2 ORDER BY 1, 2;
