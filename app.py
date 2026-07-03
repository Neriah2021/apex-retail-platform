import streamlit as st
from google.cloud import bigquery
import anthropic
import pandas as pd
import plotly.express as px
import os
from dotenv import load_dotenv

load_dotenv('config.env')

st.set_page_config(
    page_title="Apex Retail Corporation — Finance Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

PROJECT_ID = "project-3887205e-dca0-460f-b5b"
DATASET_ID = "Apex_Retail_Corporation"

bq_client = bigquery.Client(project=PROJECT_ID)
claude_client = anthropic.Anthropic(api_key=os.environ.get('ANTHROPIC_API_KEY') or os.getenv('ANTHROPIC_API_KEY'))


def safe_text(value):
    text = str(value) if value is not None else ""
    return text.replace("$", "\\$")


def run_query(sql: str) -> pd.DataFrame:
    return bq_client.query(sql).to_dataframe()


SCHEMA_CONTEXT = """
You are a senior data analyst at Apex Retail Corporation, a large US retail company.
You have access to these BigQuery tables in `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation`:

1. sales_transactions (~25M rows)
   Columns: transaction_id, transaction_date (DATE), store_id, product_id, customer_id,
   channel (values: 'In-Store', 'Online - Ship to Home', 'Online - Pickup'),
   quantity (INTEGER), unit_cost, list_price,
   discount_type (values: 'None', 'Clearance', 'Seasonal Promo', 'Loyalty Discount', 'Bulk Discount', 'Flash Sale'),
   discount_pct (0.0 to 0.4), sale_price, gross_revenue, total_cost_of_goods,
   gross_margin, margin_pct (decimal e.g. 0.40 means 40%), is_return (BOOLEAN)

2. stores (500 rows)
   Columns: store_id, store_name, region (values: 'Northeast','Southeast','Midwest','Southwest','West','Pacific Northwest'),
   state (2-letter US state code), store_type (values: 'Supercenter','Neighborhood Market','Express'),
   business_unit_id (e.g. 'BU01'), square_footage (INTEGER), opened_date (DATE)

3. products (50,000 rows)
   Columns: product_id, product_name, category, business_unit_name, unit_cost, list_price
   business_unit_name values: 'Grocery & Consumables', 'Electronics & Technology', 'Apparel & Home'
   category values within Grocery & Consumables: 'Beverages', 'Snacks', 'Household Cleaning', 'Personal Care', 'Pet Supplies'
   category values within Electronics & Technology: 'Computers', 'Mobile Devices', 'TV & Audio', 'Smart Home', 'Accessories'
   category values within Apparel & Home: "Men's Apparel", "Women's Apparel", 'Kids & Baby', 'Home Furnishings', 'Bedding & Bath'
   IMPORTANT: When user says 'Grocery' or 'Consumables', use: p.business_unit_name = 'Grocery & Consumables'
   IMPORTANT: When user says 'Electronics', use: p.business_unit_name = 'Electronics & Technology'
   IMPORTANT: When user says 'Apparel' or 'Home goods', use: p.business_unit_name = 'Apparel & Home'

4. customers (2M rows)
   Columns: customer_id, signup_channel, signup_date (DATE),
   loyalty_tier (values: 'Standard', 'Plus', 'Premium'), region

5. business_units (6 rows)
   Columns: unit_id (BU01-BU06), unit_name, division
   unit_name values: 'Grocery & Consumables', 'Electronics & Technology', 'Apparel & Home',
   'E-Commerce & Digital', 'Supply Chain & Logistics', 'Corporate & Shared Services'

6. headcount (~35k rows)
   Columns: employee_id, store_id, business_unit_id, role, hourly_rate (FLOAT),
   hire_date (DATE), employment_status (values: 'Active', 'Terminated')

7. acquisition_costs (288 rows)
   Columns: channel, month (STRING format 'YYYY-MM'), spend, customers_acquired, blended_cac

8. income_statement (216 rows)
   Columns: business_unit_id, month (STRING format 'YYYY-MM'),
   revenue, cost_of_goods_sold, gross_profit, sga_expense, depreciation_amortization,
   operating_income, interest_expense, pretax_income, tax_expense, net_income

9. balance_sheet (216 rows)
   Columns: business_unit_id, month (STRING format 'YYYY-MM'),
   cash_and_equivalents, accounts_receivable, inventory, other_current_assets,
   total_current_assets, property_plant_equipment_net, total_assets,
   accounts_payable, short_term_debt, accrued_liabilities, total_current_liabilities,
   long_term_debt, total_liabilities, common_stock, retained_earnings, total_equity

10. financial_ratios (216 rows)
    Columns: business_unit_id, month (STRING format 'YYYY-MM'),
    current_ratio, quick_ratio, gross_margin_pct, operating_margin_pct, net_margin_pct,
    return_on_assets_pct, return_on_equity_pct, debt_to_equity, debt_to_assets,
    interest_coverage_ratio, inventory_turnover, asset_turnover

STRICT RULES:
- Always use fully qualified table names: `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.table_name`
- Return ONLY the SQL query. No explanation, no markdown, no backticks, no comments.
- Use standard BigQuery SQL syntax only.
- For date filtering on transaction_date use: EXTRACT(YEAR FROM transaction_date) = 2024
- For month string filtering use: month LIKE '2024%'
- Limit to 500 rows for non-aggregated queries.
- Always include ORDER BY.
- margin_pct is stored as a decimal (0.40 = 40%). Multiply by 100 when displaying as percentage.
- Never use dollar signs anywhere in output.
"""


def generate_sql(question: str) -> str:
    message = claude_client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": f"{SCHEMA_CONTEXT}\n\nQuestion: {question}\n\nSQL:"}]
    )
    sql = message.content[0].text.strip()
    for fence in ["```sql", "```SQL", "```"]:
        if sql.startswith(fence):
            sql = sql[len(fence):]
    if sql.endswith("```"):
        sql = sql[:-3]
    return sql.strip()


def generate_insight(question: str, df: pd.DataFrame) -> str:
    summary = df.head(10).to_string(index=False)
    message = claude_client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": f"""You are a senior finance analyst at Apex Retail Corporation.

Question asked: "{question}"
Data returned ({len(df)} rows total, showing top 10):
{summary}

Write 2-3 sentences summarizing the key finding. Be specific with numbers.
Write all amounts in words (e.g. "4.1 billion dollars" not "$4.1B").
No bullet points. No dollar signs. Plain prose only."""}]
    )
    return message.content[0].text.strip()


EXAMPLE_QUESTIONS = [
    "Which region has the highest gross margin percentage?",
    "What is the total revenue by channel for 2024?",
    "Which product category has the most returns?",
    "Show me the top 10 stores by gross revenue in 2025",
    "What is the customer acquisition cost by channel over 2024?",
    "Which business unit has the highest operating margin?",
    "What discount type causes the most margin erosion?",
    "Show me monthly revenue trend for Grocery and Consumables",
    "Which loyalty tier generates the most revenue?",
    "What is the current ratio by business unit for the latest month?",
    "Which state has the highest revenue per store?",
    "How many active employees does each business unit have?",
    "What percentage of transactions are returns by channel?",
    "Show me the debt to equity ratio trend for all business units",
    "Which store type has the highest average transaction value?",
    "What is the revenue split between online and in-store for 2025?",
    "Which category has the lowest gross margin?",
    "Show me net income by business unit for 2024",
    "What is the average customer acquisition cost by signup channel?",
    "Which region has the most stores?",
]

st.sidebar.title("Apex Retail Corporation")
st.sidebar.markdown("Finance Intelligence Platform")
st.sidebar.divider()

page = st.sidebar.radio("Navigate", [
    "Ask a Question",
    "CFO Dashboard",
    "Regional Performance",
    "Marketing & Acquisition",
    "Store Operations"
])

if page == "Ask a Question":
    st.title("Ask Anything About Apex Retail")
    st.markdown("Type any business question in plain English. The system translates it to SQL, queries 25 million rows of live data, and returns the answer with an AI-generated insight.")
    st.divider()

    selected_example = st.selectbox(
        "Or choose an example question",
        ["— select a question —"] + EXAMPLE_QUESTIONS
    )
    if selected_example != "— select a question —":
        st.session_state['question'] = selected_example

    st.divider()
    question = st.text_input(
        "Your question",
        value=st.session_state.get('question', ''),
        placeholder="e.g. Which region has the highest gross margin percentage?"
    )

    if st.button("Get Answer", type="primary") and question:
        with st.spinner("Generating SQL..."):
            try:
                sql = generate_sql(question)
            except Exception as e:
                st.error(f"Could not generate SQL: {e}")
                sql = None

        if sql:
            with st.expander("View generated SQL"):
                st.code(sql, language="sql")

            with st.spinner("Querying BigQuery..."):
                try:
                    df = run_query(sql)
                except Exception as e:
                    st.error(f"Query failed: {e}")
                    df = None

            if df is not None and not df.empty:
                with st.spinner("Generating insight..."):
                    try:
                        insight = generate_insight(question, df)
                        st.info(safe_text(insight))
                    except Exception:
                        pass

                st.success(f"Query returned {len(df):,} rows")
                st.dataframe(df, use_container_width=True, hide_index=True)

                numeric_cols = df.select_dtypes(include='number').columns.tolist()
                cat_cols = df.select_dtypes(include='object').columns.tolist()

                if cat_cols and numeric_cols and 1 < len(df) <= 100:
                    fig = px.bar(df.head(25), x=cat_cols[0], y=numeric_cols[0],
                                 title=f"{numeric_cols[0].replace('_', ' ').title()} by {cat_cols[0].replace('_', ' ').title()}",
                                 color=numeric_cols[0], color_continuous_scale='Blues')
                    fig.update_layout(showlegend=False, xaxis_tickangle=-30)
                    st.plotly_chart(fig, use_container_width=True)
                elif numeric_cols and len(df) > 100:
                    fig = px.line(df, x=df.columns[0], y=numeric_cols[0],
                                  title=f"{numeric_cols[0].replace('_', ' ').title()} Trend")
                    st.plotly_chart(fig, use_container_width=True)

            elif df is not None:
                st.info("Query returned no results.")

elif page == "CFO Dashboard":
    st.title("CFO Dashboard")
    st.markdown("Financial ratios and income statement trends across all business units.")
    st.divider()

    with st.spinner("Loading financial data..."):
        ratios_df = run_query("""
            SELECT r.business_unit_id, b.unit_name, r.month,
                   r.gross_margin_pct, r.operating_margin_pct, r.net_margin_pct,
                   r.current_ratio, r.debt_to_equity, r.return_on_equity_pct,
                   r.interest_coverage_ratio, r.return_on_assets_pct
            FROM `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.financial_ratios` r
            JOIN `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.business_units` b
              ON r.business_unit_id = b.unit_id
            ORDER BY r.month, r.business_unit_id
        """)

    latest_month = ratios_df['month'].max()
    latest = ratios_df[ratios_df['month'] == latest_month]

    st.subheader(f"Latest Month: {latest_month}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avg Gross Margin", f"{latest['gross_margin_pct'].mean():.1f}%")
    c2.metric("Avg Operating Margin", f"{latest['operating_margin_pct'].mean():.1f}%")
    c3.metric("Avg Current Ratio", f"{latest['current_ratio'].mean():.2f}x")
    c4.metric("Avg Debt to Equity", f"{latest['debt_to_equity'].mean():.2f}x")

    st.divider()

    ratios_df['quarter'] = ratios_df['month'].str[:4] + '-Q' + \
        ((ratios_df['month'].str[5:7].astype(int) - 1) // 3 + 1).astype(str)
    quarterly = ratios_df.groupby(['unit_name', 'quarter'])['gross_margin_pct'].mean().reset_index()
    fig = px.line(quarterly, x='quarter', y='gross_margin_pct', color='unit_name',
                  title='Gross Margin % by Business Unit (Quarterly Average)', markers=True)
    fig.update_layout(legend_title_text='Business Unit', xaxis_title='Quarter',
                      yaxis_title='Gross Margin %', xaxis_tickangle=-30)
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        fig2 = px.bar(latest.sort_values('operating_margin_pct', ascending=False),
                      x='unit_name', y='operating_margin_pct',
                      title='Operating Margin % by Business Unit',
                      color='operating_margin_pct', color_continuous_scale='Blues')
        fig2.update_layout(showlegend=False, xaxis_tickangle=-30)
        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        fig3 = px.bar(latest.sort_values('return_on_equity_pct', ascending=False),
                      x='unit_name', y='return_on_equity_pct',
                      title='Return on Equity % by Business Unit',
                      color='return_on_equity_pct', color_continuous_scale='Greens')
        fig3.update_layout(showlegend=False, xaxis_tickangle=-30)
        st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Full Ratio Table — Latest Month")
    st.dataframe(
        latest[['unit_name', 'gross_margin_pct', 'operating_margin_pct', 'net_margin_pct',
                'current_ratio', 'debt_to_equity', 'return_on_equity_pct',
                'interest_coverage_ratio']].sort_values('gross_margin_pct', ascending=False),
        use_container_width=True, hide_index=True
    )

elif page == "Regional Performance":
    st.title("Regional Performance")
    st.markdown("Revenue, margin, and store performance by US region and state.")
    st.divider()

    with st.spinner("Loading regional data..."):
        regional_df = run_query("""
            SELECT s.region, s.state,
                   COUNT(DISTINCT t.store_id) as stores,
                   COUNT(*) as transactions,
                   ROUND(SUM(t.gross_revenue), 2) as total_revenue,
                   ROUND(AVG(t.margin_pct) * 100, 2) as avg_margin_pct,
                   ROUND(SUM(t.gross_margin), 2) as total_gross_margin
            FROM `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.sales_transactions` t
            JOIN `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.stores` s
              ON t.store_id = s.store_id
            GROUP BY s.region, s.state
            ORDER BY total_revenue DESC
        """)

    region_summary = regional_df.groupby('region').agg(
        total_revenue=('total_revenue', 'sum'),
        avg_margin_pct=('avg_margin_pct', 'mean'),
        stores=('stores', 'sum')
    ).reset_index().sort_values('total_revenue', ascending=False)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(region_summary, x='region', y='total_revenue',
                     title='Total Revenue by Region',
                     color='total_revenue', color_continuous_scale='Blues',
                     text=region_summary['total_revenue'].apply(lambda x: f"{x/1e9:.1f}B"))
        fig.update_traces(textposition='outside')
        fig.update_layout(showlegend=False, xaxis_tickangle=-20, yaxis_title='Revenue (USD)')
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.bar(region_summary, x='region', y='avg_margin_pct',
                      title='Average Gross Margin % by Region',
                      color='avg_margin_pct', color_continuous_scale='Greens')
        fig2.update_layout(showlegend=False, xaxis_tickangle=-20, yaxis_title='Avg Margin %')
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("State-level Breakdown")
    st.dataframe(regional_df, use_container_width=True, hide_index=True)

elif page == "Marketing & Acquisition":
    st.title("Marketing & Customer Acquisition")
    st.markdown("Customer acquisition cost, channel spend, and discount effectiveness.")
    st.divider()

    with st.spinner("Loading acquisition and discount data..."):
        acq_df = run_query("""
            SELECT channel, month, spend, customers_acquired, blended_cac
            FROM `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.acquisition_costs`
            ORDER BY month, channel
        """)

        discount_df = run_query("""
            SELECT discount_type,
                   COUNT(*) as transactions,
                   ROUND(AVG(discount_pct) * 100, 2) as avg_discount_pct,
                   ROUND(AVG(margin_pct) * 100, 2) as avg_margin_pct,
                   ROUND(SUM(gross_revenue), 2) as total_revenue,
                   ROUND(SUM(gross_margin), 2) as total_gross_margin
            FROM `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.sales_transactions`
            GROUP BY discount_type
            ORDER BY avg_margin_pct ASC
        """)

    acq_df['quarter'] = acq_df['month'].str[:4] + '-Q' + \
        ((acq_df['month'].str[5:7].astype(int) - 1) // 3 + 1).astype(str)
    quarterly_cac = acq_df.groupby(['channel', 'quarter'])['blended_cac'].mean().reset_index()

    fig = px.line(quarterly_cac, x='quarter', y='blended_cac', color='channel',
                  title='Customer Acquisition Cost by Channel (Quarterly Average)', markers=True)
    fig.update_layout(legend_title_text='Channel', xaxis_title='Quarter',
                      yaxis_title='CAC (USD)', xaxis_tickangle=-30)
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        channel_spend = acq_df.groupby('channel').agg({'spend': 'sum'}).reset_index()
        fig2 = px.bar(channel_spend.sort_values('spend', ascending=False),
                      x='channel', y='spend',
                      title='Total Acquisition Spend by Channel',
                      color='spend', color_continuous_scale='Oranges')
        fig2.update_layout(showlegend=False, xaxis_tickangle=-30)
        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        fig3 = px.bar(discount_df.sort_values('avg_margin_pct'),
                      x='discount_type', y='avg_margin_pct',
                      title='Avg Margin % by Discount Type',
                      color='avg_margin_pct', color_continuous_scale='RdYlGn')
        fig3.update_layout(showlegend=False)
        st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Discount Impact on Margin")
    st.dataframe(discount_df, use_container_width=True, hide_index=True)

elif page == "Store Operations":
    st.title("Store Operations")
    st.markdown("Headcount, staffing costs, returns, and operational patterns.")
    st.divider()

    with st.spinner("Loading operations data..."):
        headcount_df = run_query("""
            SELECT b.unit_name, h.role,
                   COUNT(*) as headcount,
                   ROUND(AVG(h.hourly_rate), 2) as avg_hourly_rate,
                   ROUND(SUM(h.hourly_rate * 2080), 2) as estimated_annual_payroll
            FROM `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.headcount` h
            JOIN `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.business_units` b
              ON h.business_unit_id = b.unit_id
            WHERE h.employment_status = 'Active'
            GROUP BY b.unit_name, h.role
            ORDER BY headcount DESC
        """)

        returns_df = run_query("""
            SELECT s.store_type, s.region,
                   COUNT(*) as total_transactions,
                   SUM(CAST(t.is_return AS INT64)) as total_returns,
                   ROUND(SUM(CAST(t.is_return AS INT64)) / COUNT(*) * 100, 2) as return_rate_pct
            FROM `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.sales_transactions` t
            JOIN `project-3887205e-dca0-460f-b5b.Apex_Retail_Corporation.stores` s
              ON t.store_id = s.store_id
            GROUP BY s.store_type, s.region
            ORDER BY return_rate_pct DESC
        """)

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Active Employees", f"{headcount_df['headcount'].sum():,}")
    c2.metric("Estimated Annual Payroll", f"USD {headcount_df['estimated_annual_payroll'].sum()/1e9:.2f}B")
    c3.metric("Avg Hourly Rate", f"USD {headcount_df['avg_hourly_rate'].mean():.2f}")

    col1, col2 = st.columns(2)
    with col1:
        unit_hc = headcount_df.groupby('unit_name')['headcount'].sum().reset_index().sort_values('headcount', ascending=False)
        fig = px.bar(unit_hc, x='unit_name', y='headcount',
                     title='Active Headcount by Business Unit',
                     color='headcount', color_continuous_scale='Purples')
        fig.update_layout(showlegend=False, xaxis_tickangle=-30)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        role_hc = headcount_df.groupby('role')['headcount'].sum().reset_index()
        fig2 = px.pie(role_hc, names='role', values='headcount',
                      title='Headcount by Role')
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Return Rate by Store Type and Region")
    fig3 = px.bar(returns_df, x='region', y='return_rate_pct', color='store_type',
                  barmode='group', title='Return Rate by Region and Store Type',
                  color_discrete_sequence=px.colors.qualitative.Set2)
    fig3.update_layout(xaxis_tickangle=-20, yaxis_title='Return Rate %',
                       legend_title_text='Store Type')
    st.plotly_chart(fig3, use_container_width=True)

    st.dataframe(returns_df, use_container_width=True, hide_index=True)