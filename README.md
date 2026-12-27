# Zippto Night Owl

**Night delivery lost ₹6.32 lakh across eight weeks.** Each night order contributed **−₹21.52** after staffing, compared with **+₹97.17** by day. Stop the blanket waiver, retain a paid test in Bengaluru and test fewer staffed locations in the other cities before expanding.

[Live Streamlit dashboard](https://sakshiiii00-zippto-night-owl-app-tt7iyg.streamlit.app/) · [Instant dashboard mirror](https://sakshiiii00.github.io/zippto-night-owl/) · [Report](Report.pdf) · [One-page CFO memo](CFO_Memo.pdf) · [12 answers with SQL](answers.md)

**Sakshi** · India AI Open, Round 2 · Data Analyst (Gen AI) · Build

## What changed after midnight?

| Measure | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Average basket | ₹475.08 | ₹575.30 |
| On time | 80.31% | 66.58% |
| Refunds / GMV | 2.72% | 1.81% |
| Net revenue per order | ₹113.71 | ₹138.99 |
| Rider + packaging | ₹65.00 | ₹41.81 |
| Store cost per order | ₹70.23 | ₹0.00 |
| Contribution per order | **−₹21.52** | **₹97.17** |

The night shift averaged **32.7 orders per enabled store**. At the observed ₹48.71 contribution before store costs, it takes about **47.2** to cover ₹2,300. Hyderabad had the deepest loss per order (₹52.14). Bengaluru was closest to break-even (₹1.77 loss).

### Did the fee waiver build a habit?

Of 8,968 night buyers, 7,687 placed at least two night orders. That **85.72%** describes buyers who chose to order. To measure the effect of the waiver, the experiment includes all 42,000 assigned customers, even those with zero orders.

| Eight-week measure | Control | Free delivery | Free minus control, 95% CI |
|---|---:|---:|---:|
| Night orders per assigned user | 0.6501 | 0.7467 | +0.0966 [0.0670, 0.1262] |
| Conversion | 21.18% | 21.53% | +0.35 pp [−0.43, 1.14] |
| AOV | ₹474.54 | ₹475.54 | +₹0.99 [−4.21, 6.19] |
| Night contribution per order | −₹8.31 | −₹32.91 | −₹24.60 [−26.17, −23.03] |
| Night contribution before store costs per assigned user | ₹40.30 | ₹27.82 | −₹12.48 [−14.16, −10.80] |

The **14.85% relative lift** in orders per assigned user (95% CI 10.09% to 19.83%) faded from 36.57% in week one to −0.03% in week eight. Daytime orders per assigned user showed no clear gain. The assignment identifies the fee effect. Both arms could order at night, so evaluating the launch itself requires a separate control.

## Reproduce the project

Use Python 3.11 or 3.12, SQLite 3.30+ and Node.js 18+ for the optional dashboard test. Run from the repository root. The hosted app reads only the precomputed aggregate dashboard. To view it offline, open [index.html](index.html) locally.

```bash
python -m pip install -r requirements.txt
python build.py
python experiment.py
python dashboard.py
python verify.py
node test_dashboard.cjs
python report.py
python -m streamlit run app.py
```

[Original v1.1 ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) downloads automatically. For an offline run, save it as `data/source.zip`. The build checks its SHA-256, creates a local SQLite database and exports the answers. The report typesets reviewed interpretations for this exact version using Arial on Windows or DejaVu Sans on Linux. The public files contain aggregated data. Individual records and the local database stay out of Git.

## Evidence and methods

| Requirement | Where to look |
|---|---|
| Data quality | [Audit](audit.json), [city mappings](city_mapping.csv), [pipeline](build.py), report p. 2 |
| Unit economics | [Bands](band.csv), [city × band](city_band.csv), [city × hour](city_hour.csv), [week × band](week_band.csv), [arm × band](experiment_group_band.csv) |
| 12 business questions | [Answer table](answers.md), [CSV with queries](answers.csv), [executable SQL](answers.sql) |
| Randomization and estimates | [Method](experiment.py), [balance](balance.csv), [effects and 95% CIs](effects.csv), [weekly comparison](weekly.csv) |
| Dashboard | [Streamlit entry point](app.py), [aggregate builder](dashboard.py), [interface](template.html), [tests](test_dashboard.cjs) |
| Decision, risks and AI judgment | [CFO memo](CFO_Memo.pdf), [report pp. 1 and 6](Report.pdf), [independent checks](verify.py) |
| Bonuses | [Daytime cohorts](cohorts.csv), [forecast](forecast.csv), [backtest](backtest.csv) and rule-based chat in the live dashboard |

**Reading the CSVs.** Economics files report order counts, component averages in INR, total contribution, and ratios on a 0–1 scale. The effects table uses percentage points for conversion and repeat, INR for monetary outcomes and orders for frequency. The relative lift row shows the original rates and a percentage effect. Its p-value tests equal rates. Weekly rows use a constant assigned denominator.

## Walkthrough

1. **Why clean before filtering?** The 102,224 UTC records include 17,710 whose raw clock implies the wrong band. Convert to IST before assigning the date, week or hour. The night interval is midnight inclusive to 04:00 exclusive. Launch is 28 September 2026 at midnight IST.
2. **Why preserve refund IDs?** A refund has its own ID ending in `-R`. Remove duplicates using complete event IDs first. Link negative GMV to the original delivery after deduplication. Booking by refund time would misclassify 4,303 refunds.
3. **Why is the loss credible?** The supplied rule is 22% × (GMV − discount) + fee − rider − packaging − store allocation. Calendar charges cover every enabled store for 56 nights. All 896 had orders. Subtracting the full calendar in SQL agrees with summing order-level charges in Python. Reversing the goods margin on refunds would deepen the night loss to ₹24.36 per order.
4. **Could the experiment be wrong?** Signup age differed slightly. Covariate adjustment changes the absolute frequency estimate from +0.0966 to +0.0968. Weekly comparisons are exploratory. Shared stores can create spillovers. Use variable contribution to assess the waiver at a fixed footprint.
5. **What should be tested next?** Randomize coverage across matched store clusters and measure contribution after avoidable costs, service levels, refunds and daytime displacement. The 14,152-order four-week forecast assumes the same offer and footprint. Reforecast if either changes.

**AI judgment.** AI helped draft code and analysis. Its first city transformation missed trailing whitespace in 20,665 rows. A failed dimension check exposed the error. Trimming and remapping restored agreement with all three dimensions for non-test events. [Independent SQL validation](verify.py) recomputes the headline measures from raw events and compares each answer with its query.

