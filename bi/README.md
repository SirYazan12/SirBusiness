# Power BI practice model

These CSVs contain only seeded fictional rows. Recreate them from root with `.venv\Scripts\python.exe -m tools.bi`. This creates an isolated temporary database and ignores edits in the interactive demo. Source queries are in analysis.sql. Power BI Desktop was unavailable. No PBIX or executed DAX is claimed.

## Power Query

Get Data → Text/CSV for each file under data, choose UTF-8 comma separated, then Transform Data. Use file stems as table names. Set Day and PaidDay to Date via ISO format and blank PaidDay to null. Use Whole Number for identifiers, Year, Month, Target, Cents and the four monetary components. Keep Category, Business, Currency, Arabic, MonthKey, Metric and Kind as text. Each transaction is one recognized event, each budget is one target per business and starting month. All amounts are hundredths of SAR.

Mark DimDate[Day] as the date table. Use single-direction one-to-many relationships from DimBusiness[BusinessID] and DimDate[Day] to both facts on like names, plus DimCategory[Category] to FactTransactions[Category]. Add an inactive relationship from DimDate[Day] to FactTransactions[PaidDay]. Avoid many-to-many relationships and bidirectional filters. Keep one business selected. Category does not slice whole-company budgets, so disable that visual interaction.

## Measures

Create each measure separately. Compare full months using the MonthKey slicer.

```dax
Total Revenue = DIVIDE(SUM(FactTransactions[Revenue]),100)
Total Expenses = DIVIDE(SUM(FactTransactions[Expenses]),100)
Gross Profit = [Total Revenue] - DIVIDE(SUM(FactTransactions[COGS]),100)
Net Profit = [Total Revenue] - [Total Expenses]
Profit Margin = IF([Total Revenue] > 0, DIVIDE([Net Profit],[Total Revenue]))
Revenue Growth =
 VAR PriorRevenue = CALCULATE([Total Revenue],DATEADD(DimDate[Day],-1,MONTH))
 RETURN IF(PriorRevenue > 0, DIVIDE([Total Revenue]-PriorRevenue,PriorRevenue))
Expense Budget = CALCULATE(DIVIDE(SUM(FactBudgets[Target]),100),FactBudgets[Metric]="expenses")
Budget Variance = IF(NOT ISBLANK([Expense Budget]),[Total Expenses]-[Expense Budget])
Cash Flow = CALCULATE(DIVIDE(SUM(FactTransactions[Cash]),100),USERELATIONSHIP(DimDate[Day],FactTransactions[PaidDay]))
```

Format margin and growth as percentages. Use a 16:9 page, business and year-month slicers, four KPI cards, trend lines by MonthKey, a category bar chart and a budget matrix. Use #34453C headings on #F4F6F1. Flag positive expense variance as unfavorable. Reconcile Dune Café November 2026 to SAR 100,908 revenue, 67,851 expenses, 33,057 profit and 30,399 net cash movement. An inactive settlement relationship matters when a sale is collected next month.

## Additional review measures
The final queries in analysis.sql compute month-over-month growth with an adjacent-month check and reconcile operating cash using net open invoices. The latter should produce zero residual per business. Create the following measures separately. Verify with full-month date selections. These are proposed DAX measures awaiting Power BI Desktop execution.

    Gross Margin = DIVIDE([Gross Profit], [Total Revenue])
    Prior Month Profit = CALCULATE([Net Profit],DATEADD(DimDate[Day],-1,MONTH))
    Profit Change = IF(NOT ISBLANK([Prior Month Profit]),[Net Profit]-[Prior Month Profit])
    Operating Cash = CALCULATE([Cash Flow],FactTransactions[Kind] IN {"sale","cost","expense"})
    Cash Conversion = IF([Net Profit]>0,DIVIDE([Operating Cash],[Net Profit]))

For a cash page use a monthly column chart of Operating Cash, a line for Net Profit and a table of the underlying entries. For the November café case the gap is SAR 2,658. Use the operating filter to keep funding out of this comparison.
