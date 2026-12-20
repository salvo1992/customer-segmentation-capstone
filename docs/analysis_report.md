# Customer Segmentation Study — Analytical Report

**Salvatore Di Maria | Data Analysis Capstone**  
**Period:** 1 December 2009–9 December 2011  
**Source:** Chen, D. (2012), Online Retail II, UCI Machine Learning Repository.

## Executive summary

The study identifies four descriptive customer segments using transaction-level RFM and K-means clustering. Of 1,067,371 original invoice lines, 776,596 eligible positive purchase lines remain, representing 5,852 identified customers and £17.07 million of gross merchandise sales.

The top 1,353 customers (23.1%) generate just over 80% of these identified gross sales. Champions represent only 20.3% of customers but generate 73.5% of identified sales; At Risk customers represent 33.5% and generate 3.6%. A targeted loyalty program and a controlled win-back trial are therefore more defensible than a single campaign for all customers.

## Data preparation and method

Both original UCI worksheets (525,461 and 541,910 rows) are included. Exact duplicates are removed, dates and numerical types standardized, and non-merchandise codes separated. Cancelled invoices and negative quantities are excluded from positive purchase events. We calculate the value of negative-quantity merchandise returns from rows captured before excluding missing or invalid customer IDs. These returns total £716,462.57. Missing or invalid IDs are removed from customer segmentation, not imputed.

| Sequential ETL stage | Rows |
|---|---:|
| Original invoice lines | 1,067,371 |
| Exact duplicates removed | 34,335 |
| Invalid/missing transaction fields removed | 0 |
| Administrative/voucher/test codes removed | 5,800 |
| Non-positive unit prices or zero quantities removed | 5,964 |
| Cancelled/negative-quantity lines removed | 17,915 |
| Missing/invalid customer IDs removed | 226,761 |
| Retained purchase lines | 776,596 |

Customer-level features: Recency in days at 10 December 2011, Frequency as distinct purchase invoices, and Monetary as positive merchandise expenditure in GBP. High-value customers are retained. RFM is log1p-transformed and standardized before K-means (seed 42, 20 initializations). Several cluster counts are compared using inertia and silhouette.

| K | Silhouette |
|---|---:|
| 2 | 0.4443 |
| 3 | 0.3523 |
| 4 | 0.3661 |
| 5 | 0.3449 |
| 6 | 0.3380 |

K=4 is chosen as the highest silhouette among K=3–6, a declared business constraint supporting at least three differentiated groups. K=2 has the best unrestricted score; four clusters offer more actionable detail at the cost of weaker separation. A silhouette of 0.366 indicates moderate separation with overlap, not predictive accuracy.

## Customer segment profiles

| Segment | Customers | Customer share | Gross sales | Sales share | Median R (days) | Median F (invoices) | Median M (GBP) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Champions | 1,190 | 20.3% | £12.55m | 73.5% | 17 | 13 | £4,891.53 |
| Cooling regulars | 1,444 | 24.7% | £2.85m | 16.7% | 185.5 | 4 | £1,452.64 |
| Recent light buyers | 1,259 | 21.5% | £1.06m | 6.2% | 24 | 3 | £716.57 |
| At Risk | 1,959 | 33.5% | £0.62m | 3.6% | 402 | 1 | £275.40 |

Segment names are descriptive interpretations of cluster medians, not supervised labels.

### Business question 1 — Who generates 80% of revenue?

Sorting identified customers individually by gross spend shows that 1,353 (23.1%) generate 80.01% of identified gross merchandise sales. Ranked whole clusters reach the threshold with Champions plus Cooling regulars, generating 90.2% of identified gross sales.

Identified sales represent 86.9% of all eligible gross merchandise sales (£19.64m); £2.58m cannot be attributed to valid customer IDs. Against the broader denominator including anonymous sales, 2,658 identified customers (45.4% of identified customers) cross the 80% threshold. Champions, Cooling regulars and Recent light buyers account for 83.7% of all eligible gross merchandise sales. This is not net accounting revenue: shipping, administrative codes and cancellations are excluded.

### Business question 2 — Champions versus At Risk

Champions are 20.3% of identified customers, with median 13 purchase invoices and only 17 days since last purchase. At Risk is 33.5%, with a median of one invoice and 402 days since purchase. The distinction indicates observed behavior; it does not prove loyalty or actual future churn.

### Business question 3 — Campaigns

| Segment | Evidence | Proposed experiment | Primary outcome |
|---|---|---|---|
| Champions | High historical spend and frequency; highest newly observed item proxy (6.0%) | Recognition and early access to new items versus usual messaging | Incremental gross margin; repeat purchase |
| Cooling regulars | Moderate historical spend; median recency 185.5 days | Personalized product reminders versus holdout | Incremental repeat purchases |
| Recent light buyers | Recent activity, lower spend; highest low-price line proxy (52.4%) | Value bundle versus regular-price offer | Incremental gross margin and conversion |
| At Risk | Median recency 402 days | One controlled win-back offer versus no offer | Reactivation; incremental margin |

The low-price proxy is the mean customer-level fraction of lines priced at or below £1.95 (the identified purchase-line median). Across groups it ranges from 49.6% to 52.4%, a small difference. The new-item proxy is the mean customer-level fraction of lines within 30 days of a product code's first observed identified sale, excluding the dataset's initial 30-day warm-up; it ranges from 3.9% to 6.0%. Neither measure establishes price elasticity, launch date, or trend preference. These are exploratory campaign hypotheses. Randomized control groups and margin data are required before scaling.

## Limitations and responsible use

The historical dataset includes wholesalers and international customers. Exact duplicate removal is an assumption because no unique line-level identifier exists. Missing IDs restrict customer coverage. We audit returns separately, without matching them to original invoices. The monetary measure is gross sales, not net revenue or profit. RFM is sensitive to the fixed observation period and may confound seasonality and customer tenure. Clustering is descriptive and has no ground-truth labels. No external marketing data is joined and no customer identifiers are exposed in shared outputs. Campaign consent must be determined separately.

## References

- Chen, D. (2012). Online Retail II [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. CC BY 4.0.
- Scikit-learn clustering documentation: https://scikit-learn.org/stable/modules/clustering.html
- Scikit-learn preprocessing documentation: https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html
- Plotly Dash in Jupyter: https://dash.plotly.com/dash-in-jupyter

All numbers are derived from the notebook's local computations, with aggregate CSV/JSON outputs available for verification.
