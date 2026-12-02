# DAX Measures Documentation

All business metrics in MARKETIQ are stored in a dedicated `_KPI Measures` calculation table (`24` measures) alongside a `Budget Simulator` What-If parameter table.

---

## 1. Core Financial & Funnel Metrics

Negative revenue rows (days where customer refunds exceeded daily sales) are flagged during Python cleaning (`is_revenue_negative = TRUE`) rather than deleted. `Revenue for ROAS` excludes those refund-skewed days so channel efficiency is not distorted, while `Total Revenue` preserves net accounting reality.

```dax
Total Spend =
SUM(fact_marketing_clean[spend])

Total Revenue =
SUM(fact_marketing_clean[revenue])

Revenue for ROAS =
CALCULATE(
    SUM(fact_marketing_clean[revenue]),
    fact_marketing_clean[is_revenue_negative] = FALSE()
)

ROAS =
DIVIDE([Revenue for ROAS], [Total Spend])

Total Impressions =
SUM(fact_marketing_clean[impressions])

Total Clicks =
SUM(fact_marketing_clean[clicks])

CTR =
DIVIDE([Total Clicks], [Total Impressions])

Total Purchases =
SUM(fact_marketing_clean[purchases])

Conversion Rate =
DIVIDE([Total Purchases], [Total Clicks])

CPC =
DIVIDE([Total Spend], [Total Clicks])

CPA =
DIVIDE([Total Spend], [Total Purchases])
```

---

## 2. Budget Governance

Connected to `fact_budget_clean` through the custom `dim_month_clean` bridge table (`month_key`) so monthly planned budgets align cleanly with daily marketing spend.

```dax
Planned Budget =
SUM(fact_budget_clean[planned_budget])

Actual Spend Budget =
SUM(fact_budget_clean[actual_spend])

Budget Variance =
[Actual Spend Budget] - [Planned Budget]

Budget Utilization % =
DIVIDE([Actual Spend Budget], [Planned Budget])

Spend Variance % =
DIVIDE([Total Spend] - [Planned Budget], [Planned Budget])

Is Over Budget =
IF([Budget Utilization %] > 1, "Over", "Under")
```

---

## 3. Ad Fatigue Detection

A campaign is flagged as fatigued once its daily CTR drops below 70% of its historical peak CTR after clearing the initial 3-day platform learning window.

```dax
Peak CTR =
MAXX(
    VALUES(dim_date_clean[date]),
    [CTR]
)

Is Fatigued =
IF(
    [CTR] < 0.7 * [Peak CTR] && SUM(fact_marketing_clean[Campaign Day]) > 3,
    1,
    0
)

Fatigue Day =
CALCULATE(
    MIN(fact_marketing_clean[Campaign Day]),
    FILTER(
        VALUES(fact_marketing_clean[Campaign Day]),
        [Is Fatigued] = 1
    )
)

Avg Fatigue Day =
AVERAGEX(
    VALUES(dim_campaign_clean[campaign_id]),
    [Fatigue Day]
)

Need Refresh =
COUNTROWS(
    FILTER(
        VALUES(dim_campaign_clean[campaign_id]),
        CALCULATE([Is Fatigued], LASTDATE(dim_date_clean[date])) = 1
    )
)
```

---

## 4. What-If Budget Simulator & Visual Helpers

Enables real-time revenue projection on Page 4 (`Seasonal Marketing Playbook`) by multiplying a user-controlled budget slider against historical realized ROAS.

```dax
// Calculated Parameter Table
Budget Simulator =
GENERATESERIES(0, 2000000000, 50000000)

// Simulator Measures
Budget Simulator Value =
SELECTEDVALUE('Budget Simulator'[Budget Simulator], 500000000)

Projected ROAS =
[ROAS]

Projected Revenue =
[Budget Simulator Value] * [Projected ROAS]

// Visual Event Highlight (Peak Months: March, September, November)
Highlight Event =
VAR MaxValue = MAXX(ALL(dim_month_clean), [Total Revenue]) * 1.5
VAR CurrentMonth = MAX(dim_month_clean[month_name])
RETURN
IF(
    CurrentMonth IN {"March", "September", "November"},
    MaxValue,
    BLANK()
)
```
