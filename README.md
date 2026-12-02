# MARKETIQ: Marketing Analytics & Decision Support Dashboard

[![1st Place VISBI 2026](https://img.shields.io/badge/Award-1st%20Place%20VISBI%202026-F59E0B?style=for-the-badge)](https://github.com/JyxLabs/marketiq-visbi-2026)
[![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)
[![Python](https://img.shields.io/badge/Python-Pandas%20%7C%20NumPy-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://pandas.pydata.org/)
[![DAX](https://img.shields.io/badge/DAX-24%20Measures-635BFF?style=for-the-badge)](#key-dax-measures)

**1st Place, VISBI 2026: National Power BI Dashboard Competition** (Pojok Statistika, Universitas Sebelas Maret / UNS | Jul 2026 - Aug 2026).

MARKETIQ is a 4-page Power BI marketing intelligence dashboard built to diagnose ad spend efficiency, detect creative fatigue, and plan seasonal budget allocation for an Indonesian D2C e-commerce business spending **IDR 29.5B** across 2025.

![MARKETIQ 4-Page Dashboard Tour](./assets/marketiq_tour.gif)

---

## Business Problem & Scope

The company spent **IDR 29.55B** across 63 marketing campaigns and 821M impressions in 2025, generating **IDR 52.37B** in revenue (blended ROAS **1.8x**) while running **354.8% over planned budget**. Leadership lacked visibility into four operational questions:

1. **Where is budget leaking, and is the 354.8% budget overrun actually hurting profitability?**
2. **Which active campaigns are suffering from ad fatigue and need immediate creative rotation?**
3. **Which combinations of creative format, message angle, and CTA drive the highest return?**
4. **How should 2026 budgets be allocated across seasonal peaks (Ramadan, Lebaran, Double Date, Harbolnas)?**

From **106,149 raw rows across 11 tables** (4 fact, 7 dimension), the analytical scope was narrowed to marketing efficiency using a **7-table Star Schema** (2 fact, 4 dimension, 1 custom month bridge) plus 2 DAX helper tables.

---

## Key Findings

- **56x ROAS Efficiency Gap Across Channels:** Retention CRM channels dominate return (**Email Marketing 33.8x**, **WhatsApp Broadcast 18.2x**), followed by **Marketplace Ads (4.6x)**, **KOL (2.1x)**, and **Google Ads (2.1x)**. Paid social channels underperformed across every season (**Meta Ads 0.8x**, **TikTok Ads 0.6x**).
- **Why 354.8% Budget Utilization Is Not Pure Loss:** Disaggregating spend by channel shows overbudgeting concentrated in high-ROAS channels acts as profitable scaling, whereas overspending on Meta and TikTok Ads is direct capital leakage.
- **Widespread Ad Fatigue:** **57 out of 63 campaigns** ran longer than 30 days (average duration **85.5 days**), driving CTR decay below the 70% peak threshold.
- **120x Creative Combo Spread:** `Message Template + Discount` reached **24.1x ROAS**, compared to `Website Direct + Urgency` at **0.2x ROAS**.
- **Seasonal Efficiency Paradox:** **Double Date (2.3x ROAS)** outperformed **Harbolnas (1.3x ROAS)** because heavy competitor bidding during Harbolnas inflated acquisition costs. Q3 (peaking in September at **IDR 9.31B revenue** and **3.1x ROAS**) was the strongest quarter.

---

## Dashboard Walkthrough

### Page 1: Executive Overview
Tracks macro financial health (Total Spend, ROAS, Impressions, CTR, Budget Utilization), monthly Revenue vs. Spend trends, and channel-level ROAS ranking.

![Page 1 - Executive Overview](./assets/page1_overview.png)

### Page 2: Campaign Performance & Ad Fatigue
Automates ad fatigue detection by comparing daily CTR against each campaign's historical peak CTR, maps campaigns into a 4-quadrant efficiency matrix (`Scale Up`, `Hidden Gem`, `Cut`, `Money Drain`), and flags campaigns needing creative refresh.

![Page 2 - Campaign Performance and Ad Fatigue](./assets/page2_campaign_fatigue.png)

### Page 3: Creative Intelligence
Cross-tabulates `Creative Type x Content Angle` in a ROAS heatmap, highlights the Best Combo (`24.1x`) vs. Avoid Combo (`0.2x`), and compares Conversion Rate across CTAs and creative formats.

![Page 3 - Creative Intelligence](./assets/page3_creative_intelligence.png)

### Page 4: Seasonal Marketing Playbook & Budget Simulator
Combines a `Season x Channel` ROAS matrix, quarterly seasonal trends, actionable `Scale Up` / `Avoid` recommendations, and an interactive **What-If Budget Simulator** (e.g., IDR 1.2B budget input projects IDR 2.1B revenue based on historical realized ROAS).

![Page 4 - Seasonal Marketing Playbook](./assets/page4_seasonal_playbook.png)

---

## Data Architecture & Star Schema

![MARKETIQ Star Schema](./assets/star_schema.svg)

### Dataset Scope & Data Dictionary

The raw competition dataset contained **106,149 rows across 11 tables** (4 fact, 7 dimension). Tables outside the marketing attribution scope (such as `fact_orders` with only 1,490 rows, `dim_customer`, `dim_product`, `dim_kol`, and `fact_web_events`) were excluded to keep the model focused and statistically reliable.

| Table | Role | Rows | Key Columns / Modeling Notes |
| :--- | :--- | ---: | :--- |
| `fact_marketing_clean` | Fact | 15,849 | Daily spend, impressions, clicks, purchases, revenue, `is_revenue_negative` flag |
| `fact_budget_clean` | Fact | 228 | Monthly `planned_budget`, `actual_spend`, `budget_utilization_pct`, `budget_variance` |
| `dim_date_clean` | Dimension | 365 | Daily calendar (`date_id`), `campaign_season`, added `month_key` (`YYYY-MM`) |
| `dim_channel_clean` | Dimension | 12 | `channel_name`, `channel_type`, `platform`, `paid_or_organic` |
| `dim_campaign_clean` | Dimension | 62 | `campaign_name`, `start_date`, `end_date`, `duration_days`, `date_swapped_flag` |
| `dim_ad_content_clean` | Dimension | 194 | `creative_type`, `content_angle`, `CTA`, `offer_type`, `ad_format` |
| `dim_month_clean` | Bridge | 12 | Custom bridge table connecting daily `dim_date` and monthly `fact_budget` via `month_key` |
| `_KPI Measures` | Helper | 1 | Houses all 24 DAX measures |
| `Budget Simulator` | Parameter | 41 | What-If `GENERATESERIES` table for real-time revenue projection |

---

## Data Cleaning Pipeline

Raw CSV files were audited and cleaned using Python (`Pandas`, `NumPy`) in [`scripts/data_cleaning.py`](./scripts/data_cleaning.py) before loading into Power BI:

| Table | Issue Found | Resolution | Rationale |
| :--- | :--- | :--- | :--- |
| `fact_budget` | `planned_budget` and `actual_spend` stored as strings | Converted to float via `pd.to_numeric()` | Required before any variance or utilization calculation |
| `fact_marketing_daily` | Negative daily `revenue` rows (refunds > sales) | Added `is_revenue_negative` boolean flag | Preserves net revenue truth while excluding refund days from ROAS |
| `fact_marketing_daily` | `kol_id` 89.53% NULL | Left as NULL | Structural NULL for non-KOL channels |
| `dim_campaign` | Swapped `start_date` / `end_date` on `CMP0011` | Swapped dates, added `date_swapped_flag` and `duration_days` | Enables accurate Ad Fatigue duration tracking |
| `dim_ad_content` | Potential casing inconsistency | Standardized to Title Case | Prevents split groups in Creative Matrix heatmap |
| `dim_date` / `fact_budget` | Grain mismatch (daily vs. monthly) | Created `dim_month_clean` bridge table (`YYYY-MM`) | Clean 1-to-many star schema filtering in Power BI |

---

## Key DAX Measures

Full definitions for all 24 measures and the What-If Parameter table are documented in [`dax/measures.md`](./dax/measures.md). Core highlights:

- **Refund-Safe ROAS:** `DIVIDE(CALCULATE(SUM(fact_marketing_clean[revenue]), fact_marketing_clean[is_revenue_negative] = FALSE()), [Total Spend])`
- **Automated Ad Fatigue Flag:** `IF([CTR] < 0.7 * [Peak CTR] && SUM(fact_marketing_clean[Campaign Day]) > 3, 1, 0)`
- **What-If Revenue Projection:** `[Budget Simulator Value] * [Projected ROAS]`

---

## Repository Structure

```text
marketiq-visbi-2026/
├── assets/
│   ├── marketiq_tour.gif
│   ├── page1_overview.png
│   ├── page2_campaign_fatigue.png
│   ├── page3_creative_intelligence.png
│   ├── page4_seasonal_playbook.png
│   └── star_schema.svg
├── dax/
│   └── measures.md
├── scripts/
│   └── data_cleaning.py
├── .gitignore
└── README.md
```

*Note: Raw competition CSV files and the `.pbix` binary are excluded via `.gitignore` to keep this repository lightweight and compliant with competition data rules.*
