# GrowthLens - Business Requirements

Product Growth & Experimentation Analytics
Phase 3 - Business Requirements & Real-World Dataset Acquisition

## 1. Business Problem

The business operates a digital commerce platform that receives customer traffic from multiple acquisition channels. Management lacks a sufficiently detailed understanding of:

- How customers move through the purchase journey and where they drop off
- Whether customers return after their first visit and how often they repurchase
- Which acquisition channels deliver valuable customers versus high-traffic, low-conversion traffic
- Whether randomized product experiments produce statistically significant improvements in key outcomes

Without reliable metrics and evidence-based analysis, growth decisions are made on intuition rather than data. The GrowthLens analytics initiative establishes the metrics, datasets, and analytical foundation needed to identify evidence-based growth opportunities.

## 2. Stakeholders

### Chief Executive Officer (CEO)

**Objectives:** Understand overall business health, growth trajectory, and return on analytics investment.

**Business questions:**
- What is the total observed revenue and how is it trending?
- What percentage of visitors complete a purchase?
- How many unique users are active on the platform?
- Are growth initiatives producing measurable improvement in conversion?

**Required KPIs:** Unique observed users, sessions, transactions, observed purchase revenue, average order value, user purchase conversion rate, revenue per observed user.

**Expected decisions:** Resource allocation across product, marketing, and retention initiatives; go/no-go on growth investments.

### Product Manager

**Objectives:** Optimize the product experience to increase conversion and reduce friction in the customer journey.

**Business questions:**
- Which journey stages (product view, add-to-cart, checkout, purchase) have the largest drop-offs?
- Which devices (mobile, tablet, desktop) convert best?
- Which traffic sources drive the highest conversion rates?
- Which product categories or items are most frequently viewed and purchased?

**Required KPIs:** Product-view users, add-to-cart users, checkout users, purchase users, stage-specific conversion rates, funnel completion rate, conversion by device, conversion by traffic source.

**Expected decisions:** Prioritization of product features, checkout flow improvements, device-specific optimizations.

### Growth Manager

**Objectives:** Identify and scale acquisition channels that deliver high-value, high-retention customers.

**Business questions:**
- Which acquisition channels generate the most valuable customers (by observed revenue and retention)?
- Which channels generate high traffic but low conversion?
- How does post-acquisition behavior vary by source?
- What is the repeat purchase rate by acquisition cohort?

**Required KPIs:** Users by acquisition source, sessions by channel, conversion rate by channel, observed revenue by channel, new vs. returning users (if reliably available), repeat purchaser rate.

**Expected decisions:** Budget reallocation across acquisition channels, channel partnership decisions, campaign targeting refinements.

### Marketing Manager

**Objectives:** Measure campaign and channel effectiveness, understand audience composition.

**Business questions:**
- Which campaigns and mediums drive qualified traffic?
- What is the geographic distribution of customers?
- How does behavior differ by device and platform?
- Which customer segments are most responsive to marketing?

**Required KPIs:** Sessions by channel/source/medium, users by geo (country, city), conversion by device category, users by traffic source.

**Expected decisions:** Campaign creative and targeting adjustments, geographic focus, device-specific messaging.

### Customer Retention Manager

**Objectives:** Understand repeat purchase behavior, identify at-risk customers, improve retention.

**Business questions:**
- How frequently do customers return after their first purchase?
- Which acquisition cohorts have the highest Day 7 / Day 30 retention?
- What percentage of customers make repeat purchases?
- How long is the time between purchases?
- Which customers are high-value versus at-risk?

**Required KPIs:** Day 1 retention, Day 7 retention, Day 30 retention, cohort retention, repeat purchase rate, time between purchases, time since last purchase, observed customer revenue.

**Expected decisions:** Retention program design, win-back campaign targeting, loyalty program priorities.

### Data Analytics Team

**Objectives:** Build reliable, reproducible analytics pipelines; validate data quality; support all stakeholders with trustworthy metrics.

**Business questions:**
- Are the source datasets complete and consistent for the intended analyses?
- Which KPIs are fully supported by available data versus partially or not supported?
- What are the known limitations of each dataset?
- How should A/B test results be interpreted statistically?

**Required KPIs:** Data quality metrics, schema completeness, field nullability, pipeline run status, test coverage.

**Expected decisions:** Data source prioritization, metric definition standards, analytical methodology recommendations.

## 3. Prioritized Business Questions

### Product Performance

| Priority | Question | Required data | Supported? |
|---|---|---|---|
| P1 | How many users visit the platform? | user_pseudo_id, event_date | Partially (GA4) |
| P1 | What percentage of users complete a purchase? | event_name=purchase, user_pseudo_id | Partially (GA4) |
| P1 | Which journey stages have the largest drop-offs? | event_name sequence (page_view, add_to_cart, begin_checkout, purchase) | Partially (GA4) |
| P2 | Which devices have the strongest conversion rates? | device.category, event_name | Partially (GA4) |
| P2 | Which traffic sources have the strongest conversion rates? | traffic_source.source/medium, event_name | Partially (GA4) |

### Customer Intelligence

| Priority | Question | Required data | Supported? |
|---|---|---|---|
| P1 | How frequently do customers return? | user_pseudo_id, event_date, event_name | Partially (GA4) |
| P1 | Which acquisition cohorts have the highest retention? | user_pseudo_id, event_date, traffic_source | Partially (GA4) |
| P1 | Which customers make repeat purchases? | user_pseudo_id, event_name=purchase | Partially (GA4) |
| P2 | Which segments contribute the most revenue? | user_pseudo_id, ecommerce.purchase_revenue, device, geo | Partially (GA4) |

### Marketing Performance

| Priority | Question | Required data | Supported? |
|---|---|---|---|
| P1 | Which channels generate valuable customers? | traffic_source, ecommerce.purchase_revenue | Partially (GA4) |
| P1 | Which channels have high traffic but low conversion? | traffic_source, event_name | Partially (GA4) |
| P2 | How does behavior vary by acquisition source? | traffic_source, event_name, ecommerce | Partially (GA4) |

### Experimentation

| Priority | Question | Required data | Supported? |
|---|---|---|---|
| P1 | Does the intervention improve the primary success metric? | version (control/treatment), outcome variable | Yes (Cookie Cats) |
| P1 | Is the improvement statistically significant? | version, outcome variable | Yes (Cookie Cats) |
| P1 | What is the magnitude and uncertainty of the effect? | version, outcome variable | Yes (Cookie Cats) |
| P1 | Is there enough evidence to implement the intervention? | version, outcome variable, effect size, CI | Yes (Cookie Cats) |

**Support key:** Fully supported = all required fields verified in acquired data. Partially supported = fields exist in GA4 schema but data not yet acquired (BigQuery authentication pending). Not supported = required data not available in any acquired dataset.

## 4. KPIs to Be Defined

All KPI definitions are documented in `docs/kpi_definitions.md`. Each KPI includes its formula, required fields, grain, eligibility criteria, and feasibility status. No KPI is assumed calculable unless its required fields are verified in the source data.

## 5. Analytical Approach Principles

- **Descriptive first:** All metrics describe observed behavior; no causal claims from observational GA4 data.
- **Randomization preserved:** A/B test analysis compares assigned groups (intent-to-treat), not observed behavior after assignment.
- **No synthetic data:** All analysis uses real acquired data only.
- **Independence:** GA4 e-commerce data and the Cookie Cats experiment dataset remain independent; they are never joined.
- **Sandbox compliance:** BigQuery queries use dry runs and byte estimates; no paid billing activated.
