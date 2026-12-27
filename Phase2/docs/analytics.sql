-- PostgreSQL. Internal analyst views only, across demo clients.
CREATE OR REPLACE VIEW iq_month AS
WITH monthly AS (
 SELECT client_id, date_trunc('month',date)::date AS period,
        SUM(rupees) AS revenue, SUM(units) AS volume, COUNT(*) AS transactions
 FROM retail_sale GROUP BY 1,2
)
SELECT a.*, b.revenue AS prior_revenue,
 ROUND(100.0*(a.revenue-b.revenue)/NULLIF(b.revenue,0),2) AS growth_pct
FROM monthly a LEFT JOIN monthly b ON a.client_id=b.client_id
AND a.period=b.period+interval '1 month';

CREATE OR REPLACE VIEW iq_product AS
SELECT client_id, sku, 1+((sku-1)%50) AS brand_id, 1+((sku-1)%15) AS category_id,
       store, date, units, rupees FROM retail_sale;

CREATE OR REPLACE VIEW iq_sla AS
SELECT client_id,priority,status,COUNT(*) AS requests,
 COUNT(*) FILTER (WHERE resolved IS NULL AND due<now()) AS overdue,
 COUNT(*) FILTER (WHERE resolved<=due) AS on_time,
 COUNT(resolved) AS resolved_count,
 AVG(EXTRACT(EPOCH FROM (resolved-created))/3600) AS mean_resolution_hours
FROM retail_case GROUP BY 1,2,3;
