# Apex Retail Corporation — Finance Intelligence Platform

An enterprise-scale retail finance data platform built on 25 million synthetic sales transactions, designed to simulate the data infrastructure of a large US retail corporation. The platform combines a BigQuery data warehouse, a natural language Q&A interface powered by Claude AI, and a live Power BI dashboard connected via DirectQuery.

**Live app:** [Streamlit Finance Intelligence Platform]

---

## Overview

Apex Retail Corporation is a fictional US retail conglomerate operating 500 stores across six regions, with six business units spanning Grocery and Consumables, Electronics and Technology, Apparel and Home, E-Commerce and Digital, Supply Chain and Logistics, and Corporate and Shared Services. The platform was built to demonstrate how enterprise-scale financial data engineering works in practice, from raw transaction generation through to CFO-level financial statements and real-time BI reporting.

The core question driving the design was: what does it actually take to build the data infrastructure that answers the financial questions a CFO, Regional VP, Marketing lead, and Store Operations head each need answered, from the same underlying dataset, without manual intervention?

---

## Architecture

Data generation (Python) -> BigQuery warehouse (10 tables, 25M+ rows) -> Two front ends running in parallel: Streamlit natural language Q&A app and Power BI DirectQuery dashboard

---

## Dataset

25 million sales transactions generated across three years (2023 to 2025) with realistic seasonal patterns, discount behavior, return rates, and channel mix. Ten tables total:

- sales_transactions: 25 million rows covering revenue, COGS, gross margin, discount type, channel, and return flag at line-item grain
- stores: 500 US locations across six regions and multiple store types
- products: 50,000 SKUs across three business units and fifteen subcategories
- customers: 2 million loyalty profiles with acquisition channel and cohort date
- business_units: six divisions with P&L ownership
- headcount: 35,000 employee records with role, hourly rate, and employment status
- acquisition_costs: monthly customer acquisition cost by marketing channel
- income_statement: monthly P&L by business unit with revenue, COGS, SGA, operating income, and net income
- balance_sheet: monthly balance sheet by business unit with full asset, liability, and equity detail
- financial_ratios: computed liquidity, profitability, and leverage ratios derived from the income statement and balance sheet

---

## Natural Language Q&A

The Streamlit app accepts any plain English business question and routes it through Claude AI to generate a BigQuery SQL query, executes it against the live warehouse, and returns the result with an AI-generated analyst insight. Example questions the system handles correctly:

- Which region has the highest gross margin percentage?
- What discount type causes the most margin erosion?
- Show me monthly revenue trend for Grocery and Consumables
- Which business unit has the highest operating margin?
- What is the current ratio by business unit for the latest month?
- Which loyalty tier generates the most revenue?
- What percentage of transactions are returns by channel?

---

## Power BI Integration

Power BI Desktop connects to the BigQuery dataset via DirectQuery, meaning all dashboard visuals query live data rather than a cached import. The dashboard covers four stakeholder views: Revenue Overview for executive leadership, CFO Financials for the finance team, Marketing and Acquisition for the commercial team, and Store Operations for operational leadership.

---

## Financial Statements Layer

Unlike typical retail analytics projects that stop at transactional metrics, this platform includes a full enterprise finance layer: monthly income statements and balance sheets by business unit, with financial ratios computed directly from those statements rather than hardcoded. This supports CFO-level questions about liquidity, leverage, profitability, and return on capital across all six business units over a three-year period.

---

## Tech Stack

Python, Google BigQuery, Streamlit, Claude API (Anthropic), Plotly, Power BI Desktop (DirectQuery), pandas, numpy

---

## How to Run

1. Clone the repository
2. Install dependencies: pip install -r requirements.txt
3. Authenticate with Google Cloud: gcloud auth application-default login
4. Generate dimension data: python generate_dimensions.py
5. Generate sales data: python generate_sales.py (generates 25M rows, takes 20 to 40 minutes)
6. Generate financial statements: python generate_financials.py
7. Load to BigQuery: python load_to_bigquery.py
8. Add your Anthropic API key to config.env
9. Launch the app: streamlit run app.py

---

## Project Context

Built to demonstrate Finance Data Engineering at genuine enterprise scale. The combination of a 25 million row transactional warehouse, a natural language query layer that translates business questions into SQL, a full financial statements layer derived from operational data, and a live Power BI connection represents the kind of end-to-end data infrastructure that finance teams at large retailers actually operate, rather than a simplified portfolio demonstration.
