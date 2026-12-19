-- Run against an initialized demo SQLite database. Amounts in minor units.
SELECT business,period,revenue,expenses,profit,
 ROUND(100.0 * profit / NULLIF(revenue,0),2) AS net_margin
 FROM monthly WHERE business=1 ORDER BY period;

SELECT business,category,SUM(expenses) AS spend,
 ROUND(100.0*SUM(expenses)/SUM(SUM(expenses)) OVER(PARTITION BY business),2) AS share_pct
 FROM fact_transactions WHERE day BETWEEN '2026-11-01' AND '2026-11-30'
 AND expenses>0 GROUP BY business,category ORDER BY business,spend DESC;

SELECT t.business,t.period,t.cents AS budget,COALESCE(m.expenses,0) AS actual,
 COALESCE(m.expenses,0)-t.cents AS unfavorable_if_positive
 FROM targets t LEFT JOIN monthly m USING (business,period)
 WHERE t.metric='expenses' AND length(t.period)=7 ORDER BY t.business,t.period;

SELECT business,substr(paid,1,7) AS cash_month,SUM(cash) AS net_flow
 FROM fact_transactions WHERE paid IS NOT NULL GROUP BY business,cash_month;

-- Consecutive reporting months only. Never compare across a missing month.
WITH history AS (
 SELECT business,period,revenue,expenses,profit,
 LAG(period) OVER seq AS prior_month,
 LAG(revenue) OVER seq AS prior_sales,
 SUM(profit) OVER(PARTITION BY business ORDER BY period ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS profit_last_three_observations
 FROM monthly WHERE business BETWEEN 1 AND 4
 WINDOW seq AS (PARTITION BY business ORDER BY period)
)
SELECT history.*,CASE WHEN prior_sales>0 AND date(prior_month||'-01','+1 month')=period||'-01'
 THEN ROUND(100.0*(revenue-prior_sales)/prior_sales,2) END growth_pct
 FROM history ORDER BY business,period;

-- Match the accrual profit bridge against settled operating entries independently.
WITH bridge AS (
 SELECT business,
 SUM(CASE WHEN day BETWEEN '2026-11-01' AND '2026-11-30' THEN revenue-expenses ELSE 0 END) AS profit,
 SUM(CASE WHEN paid BETWEEN '2026-11-01' AND '2026-11-30' THEN cash ELSE 0 END) AS operating,
 SUM(CASE WHEN paid IS NULL OR paid>'2026-11-30' THEN revenue-expenses ELSE 0 END) AS open_net,
 SUM(CASE WHEN day<'2026-11-01' AND (paid IS NULL OR paid>='2026-11-01') THEN revenue-expenses ELSE 0 END) AS prior_net
 FROM fact_transactions WHERE day<='2026-11-30' AND kind IN ('sale','expense','cost') AND business BETWEEN 1 AND 4 GROUP BY business
)
SELECT business,profit,operating,open_net-prior_net AS working_capital_change,
 profit-operating-open_net+prior_net AS expected_zero FROM bridge;

