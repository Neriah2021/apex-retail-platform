"""
Dimension table generators for Apex Retail Corporation.
Run this first to produce all dimension tables before the large fact table.
"""
import pandas as pd
import numpy as np
import random
from datetime import date, timedelta

random.seed(42)
np.random.seed(42)

COMPANY_NAME = "Apex Retail Corporation"

US_REGIONS = ['Northeast', 'Southeast', 'Midwest', 'Southwest', 'West', 'Pacific Northwest']
US_STATES_BY_REGION = {
    'Northeast': ['NY', 'NJ', 'PA', 'MA', 'CT'],
    'Southeast': ['FL', 'GA', 'NC', 'SC', 'VA'],
    'Midwest': ['IL', 'OH', 'MI', 'WI', 'MN'],
    'Southwest': ['TX', 'AZ', 'NM', 'OK'],
    'West': ['CA', 'NV', 'UT', 'CO'],
    'Pacific Northwest': ['WA', 'OR', 'ID'],
}

BUSINESS_UNITS = [
    {'unit_id': 'BU01', 'unit_name': 'Grocery & Consumables', 'division': 'Retail Operations'},
    {'unit_id': 'BU02', 'unit_name': 'Electronics & Technology', 'division': 'Retail Operations'},
    {'unit_id': 'BU03', 'unit_name': 'Apparel & Home', 'division': 'Retail Operations'},
    {'unit_id': 'BU04', 'unit_name': 'E-Commerce & Digital', 'division': 'Digital Commerce'},
    {'unit_id': 'BU05', 'unit_name': 'Supply Chain & Logistics', 'division': 'Operations'},
    {'unit_id': 'BU06', 'unit_name': 'Corporate & Shared Services', 'division': 'Corporate'},
]

PRODUCT_CATEGORIES = {
    'Grocery & Consumables': ['Beverages', 'Snacks', 'Household Cleaning', 'Personal Care', 'Pet Supplies'],
    'Electronics & Technology': ['Computers', 'Mobile Devices', 'TV & Audio', 'Smart Home', 'Accessories'],
    'Apparel & Home': ["Men's Apparel", "Women's Apparel", 'Kids & Baby', 'Home Furnishings', 'Bedding & Bath'],
}

ACQUISITION_CHANNELS = ['Paid Search', 'Paid Social', 'Organic Search', 'Email', 'Affiliate', 'Direct', 'In-Store Signup', 'Referral']


def generate_stores(n_stores=500):
    rows = []
    for i in range(1, n_stores + 1):
        region = random.choice(US_REGIONS)
        state = random.choice(US_STATES_BY_REGION[region])
        store_type = random.choices(['Supercenter', 'Neighborhood Market', 'Express'], weights=[0.3, 0.5, 0.2])[0]
        business_unit = random.choice([bu['unit_id'] for bu in BUSINESS_UNITS[:3]])
        rows.append({
            'store_id': f'ST{i:04d}',
            'store_name': f'Apex Store #{i:04d} - {state}',
            'region': region,
            'state': state,
            'store_type': store_type,
            'business_unit_id': business_unit,
            'square_footage': random.choice([45000, 90000, 150000, 180000]),
            'opened_date': (date(2005, 1, 1) + timedelta(days=random.randint(0, 7500))).isoformat(),
        })
    return pd.DataFrame(rows)


def generate_products(n_products=50000):
    rows = []
    pid = 1
    for unit_name, categories in PRODUCT_CATEGORIES.items():
        for category in categories:
            n_per_cat = n_products // (len(PRODUCT_CATEGORIES) * 5)
            for j in range(n_per_cat):
                unit_cost = round(random.uniform(2.0, 350.0), 2)
                margin_multiplier = random.uniform(1.25, 2.4)
                list_price = round(unit_cost * margin_multiplier, 2)
                rows.append({
                    'product_id': f'SKU{pid:06d}',
                    'product_name': f'{category} Item {j+1}',
                    'category': category,
                    'business_unit_name': unit_name,
                    'unit_cost': unit_cost,
                    'list_price': list_price,
                })
                pid += 1
    return pd.DataFrame(rows)


def generate_customers(n_customers=2_000_000):
    cohort_start = date(2021, 1, 1)
    rows_buffer = []
    chunk_size = 200_000

    for start in range(1, n_customers + 1, chunk_size):
        end = min(start + chunk_size, n_customers + 1)
        chunk = pd.DataFrame({
            'customer_id': [f'CUST{i:08d}' for i in range(start, end)],
            'signup_channel': np.random.choice(ACQUISITION_CHANNELS, size=end - start,
                                                p=[0.22, 0.18, 0.20, 0.10, 0.08, 0.12, 0.06, 0.04]),
            'signup_date': [(cohort_start + timedelta(days=random.randint(0, 2000))).isoformat()
                             for _ in range(end - start)],
            'loyalty_tier': np.random.choice(['Standard', 'Plus', 'Premium'], size=end - start, p=[0.7, 0.22, 0.08]),
            'region': np.random.choice(US_REGIONS, size=end - start),
        })
        rows_buffer.append(chunk)
        print(f"  Generated customers {start:,} to {end-1:,}")

    return pd.concat(rows_buffer, ignore_index=True)


def generate_business_units():
    return pd.DataFrame(BUSINESS_UNITS)


def generate_headcount(stores_df):
    rows = []
    roles = [
        ('Store Associate', 12.50, 18.00),
        ('Shift Supervisor', 18.00, 24.00),
        ('Department Manager', 24.00, 32.00),
        ('Store Manager', 38.00, 52.00),
        ('Regional Manager', 60.00, 85.00),
    ]
    emp_id = 1
    for _, store in stores_df.iterrows():
        n_associates = random.randint(25, 90)
        for role, low, high in roles:
            n_for_role = n_associates if role == 'Store Associate' else max(1, n_associates // 15)
            for _ in range(n_for_role):
                hourly_rate = round(random.uniform(low, high), 2)
                rows.append({
                    'employee_id': f'EMP{emp_id:07d}',
                    'store_id': store['store_id'],
                    'business_unit_id': store['business_unit_id'],
                    'role': role,
                    'hourly_rate': hourly_rate,
                    'hire_date': (date(2018, 1, 1) + timedelta(days=random.randint(0, 2900))).isoformat(),
                    'employment_status': random.choices(
                        ['Active', 'Terminated'], weights=[0.85, 0.15])[0],
                })
                emp_id += 1
    return pd.DataFrame(rows)


def generate_acquisition_costs():
    rows = []
    base_cac = {
        'Paid Search': 45, 'Paid Social': 38, 'Organic Search': 8, 'Email': 5,
        'Affiliate': 22, 'Direct': 3, 'In-Store Signup': 12, 'Referral': 10
    }
    for channel in ACQUISITION_CHANNELS:
        for month_offset in range(36):
            month_date = date(2023, 1, 1) + timedelta(days=month_offset * 30)
            rows.append({
                'channel': channel,
                'month': month_date.isoformat()[:7],
                'spend': round(random.uniform(50000, 400000), 2),
                'customers_acquired': random.randint(500, 8000),
                'blended_cac': round(base_cac[channel] * random.uniform(0.85, 1.25), 2),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print("Generating stores...")
    stores = generate_stores()
    stores.to_csv("stores.csv", index=False)
    print(f"  {len(stores):,} stores generated")

    print("Generating products...")
    products = generate_products()
    products.to_csv("products.csv", index=False)
    print(f"  {len(products):,} products generated")

    print("Generating business units...")
    business_units = generate_business_units()
    business_units.to_csv("business_units.csv", index=False)
    print(f"  {len(business_units):,} business units generated")

    print("Generating headcount...")
    headcount = generate_headcount(stores)
    headcount.to_csv("headcount.csv", index=False)
    print(f"  {len(headcount):,} employee records generated")

    print("Generating acquisition cost data...")
    acquisition = generate_acquisition_costs()
    acquisition.to_csv("acquisition_costs.csv", index=False)
    print(f"  {len(acquisition):,} acquisition records generated")

    print("Generating customers (this will take a moment for 2M rows)...")
    customers = generate_customers()
    customers.to_csv("customers.csv", index=False)
    print(f"  {len(customers):,} customers generated")

    print("\nAll dimension tables generated successfully.")