# 🌙 Zippto Night Owl

## Late-Night Delivery: Profitability & Customer Behaviour

An end-to-end data analytics project investigating the profitability and customer behaviour of late-night grocery deliveries across four Indian cities.

## Business Problem

Zippto introduced late-night grocery delivery between midnight and 4 AM. This project investigates whether late-night orders are financially sustainable and whether free delivery encourages customers to order more frequently.

## Project Objectives

- Assess and improve raw data quality.
- Analyse day versus night order performance.
- Calculate contribution margins using the supplied cost assumptions.
- Evaluate the free-delivery experiment.
- Identify city-level profitability differences.
- Build an interactive dashboard.
- Provide actionable business recommendations.

## Tools and Technologies

- Python
- Pandas and NumPy
- DuckDB SQL
- Matplotlib and Plotly
- Streamlit
- Git and GitHub

## Data Cleaning

The project addresses:
- Duplicate order records.
- Inconsistent city names.
- Mixed UTC and IST timestamps.
- Refund transactions recorded as negative GMV.
- Test orders and cancelled transactions.

After cleaning and deduplication, the master dataset contains 336,547 unique records. The non-test delivered dataset contains 316,981 orders.

## Key Findings

- Night orders represent 16.89% of delivered orders since launch.
- Night AOV: ₹475.08; Day AOV: ₹575.30.
- Night on-time delivery: 80.31%; Day: 66.58%.
- Night contribution after fixed store costs: approximately –₹7.45 lakh.
- Night contribution per delivered order: –₹25.40.
- Hyderabad has the weakest night contribution per order.
- Free-delivery customers recorded 14.79% higher delivered night-order frequency than the control group.
- The night conversion difference was not statistically significant (p = 0.4227).

## Project Structure

- `data/` – Raw and processed datasets.
- `notebooks/` – Python analysis scripts.
- `sql/` – Business question SQL queries.
- `dashboard/` – Streamlit dashboard.
- `reports/` – Business answers, CFO memo and AI usage report.

## Run the Dashboard Locally

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

## Live Dashboard

[Open Zippto Night Owl Dashboard](https://zippto-night-owl-rdmcrvuzrjzugdvyqyhh3t.streamlit.app)

## Reports

- Business Analysis: `reports/business_answers.md`
- CFO Decision Memo: `reports/cfo_memo.md`
- AI Usage and Judgment: `reports/ai_usage.md`

## Conclusion

The analysis highlights the difference between customer demand and financial sustainability. Although late-night delivery demonstrates repeat customer behaviour, its current contribution after fixed operating costs is negative. Selective expansion, cost optimisation and targeted promotions are recommended.