# AI Usage and Judgment

## My Contribution and Where AI Helped

I completed this project independently and used AI as a supporting tool throughout the development process.

My main contribution was understanding the business problem, exploring the dataset, making analytical decisions, developing the solution and interpreting the results.

AI was helpful in several ways:

- It provided explanations of Python, SQL, data cleaning, statistical testing and business analysis concepts.
- It suggested approaches for handling duplicate orders, mixed UTC and IST timestamps, refunds and data inconsistencies.
- It helped me understand errors, debug code and improve the implementation.
- It provided useful suggestions for calculating contribution margins and evaluating the free-delivery experiment.
- It helped me develop and improve the Streamlit dashboard and organise the business findings.

Importantly, AI was not used as a substitute for my own understanding or decision-making. I used its explanations and suggestions to learn, evaluate different approaches and improve my work.

## How I Validated the Work

I did not rely entirely on AI-generated information or calculations.

I independently reviewed the logic and checked the results through:

1. Comparing Python analysis with DuckDB SQL query results.
2. Checking dataset row counts before and after removing duplicate records.
3. Verifying timestamp conversions from UTC to IST.
4. Checking how refunded, cancelled and test orders were handled.
5. Reviewing the contribution margin calculations against the provided cost assumptions.
6. Checking experiment group sizes, conversion rates, order frequency and statistical significance.
7. Running the dashboard locally and testing its filters, metrics and visualisations.

## An Example of AI-Assisted Problem Solving

During dashboard development, an initial weekly experiment chart counted night orders but did not correctly calculate night orders per assigned customer.

I understood that comparing raw order counts between groups could be misleading because the groups had different numbers of assigned customers.

I changed the approach to use the precomputed weekly night-orders-per-assigned-user metrics from the experiment analysis. This made the comparison more meaningful.

## What I Learned

This project improved my practical understanding of data analytics, Python, SQL, data quality, unit economics, A/B testing and dashboard development.

AI was a useful learning and problem-solving assistant. However, I believe the analyst must understand the data, question assumptions, validate outputs and take responsibility for the final business recommendations.

**My approach:** Use AI to learn faster and explore better solutions, but understand, verify and own the final work.