"""
Financial statements generator for Apex Retail Corporation.
Produces monthly balance sheet, income statement, and computed ratios
by business unit. Ratios are derived from statements, not hardcoded.
"""
import pandas as pd
import numpy as np
import random
from datetime import date

random.seed(11)
np.random.seed(11)

COMPANY_NAME = "Apex Retail Corporation"

BUSINESS_UNIT_IDS = ['BU01', 'BU02', 'BU03', 'BU04', 'BU05', 'BU06']
MONTHS = pd.date_range('2023-01-01', '2025-12-01', freq='MS')


def generate_income_statement():
    rows = []
    for bu in BUSINESS_UNIT_IDS:
        base_revenue = random.uniform(8_000_000, 35_000_000)
        for month in MONTHS:
            seasonal = 1.3 if month.month in (11, 12) else 1.0
            growth = 1 + (month.year - 2023) * 0.06 + month.month * 0.002
            revenue = base_revenue * seasonal * growth * random.uniform(0.92, 1.08)
            cogs = revenue * random.uniform(0.52, 0.60)
            gross_profit = revenue - cogs

            sga = revenue * random.uniform(0.14, 0.19)
            depreciation = revenue * random.uniform(0.015, 0.025)
            operating_income = gross_profit - sga - depreciation

            interest_expense = revenue * random.uniform(0.005, 0.012)
            pretax_income = operating_income - interest_expense
            tax_expense = max(0, pretax_income * 0.24)
            net_income = pretax_income - tax_expense

            rows.append({
                'business_unit_id': bu,
                'month': month.strftime('%Y-%m'),
                'revenue': round(revenue, 2),
                'cost_of_goods_sold': round(cogs, 2),
                'gross_profit': round(gross_profit, 2),
                'sga_expense': round(sga, 2),
                'depreciation_amortization': round(depreciation, 2),
                'operating_income': round(operating_income, 2),
                'interest_expense': round(interest_expense, 2),
                'pretax_income': round(pretax_income, 2),
                'tax_expense': round(tax_expense, 2),
                'net_income': round(net_income, 2),
            })
    return pd.DataFrame(rows)


def generate_balance_sheet(income_df):
    rows = []
    running_cash = {bu: random.uniform(8_000_000, 25_000_000) for bu in BUSINESS_UNIT_IDS}
    running_retained = {bu: random.uniform(15_000_000, 60_000_000) for bu in BUSINESS_UNIT_IDS}

    for _, row in income_df.sort_values(['business_unit_id', 'month']).iterrows():
        bu = row['business_unit_id']
        net_income = row['net_income']

        running_cash[bu] += net_income * 0.6
        running_retained[bu] += net_income

        inventory = row['cost_of_goods_sold'] * random.uniform(1.8, 2.6)
        ar = row['revenue'] * random.uniform(0.04, 0.08)
        ppe = random.uniform(40_000_000, 180_000_000)
        other_current = random.uniform(2_000_000, 6_000_000)

        total_current_assets = running_cash[bu] + inventory + ar + other_current
        total_assets = total_current_assets + ppe

        ap = row['cost_of_goods_sold'] * random.uniform(0.5, 0.9)
        std = random.uniform(5_000_000, 20_000_000)
        accrued = row['revenue'] * random.uniform(0.03, 0.06)
        total_current_liabilities = ap + std + accrued

        ltd = random.uniform(30_000_000, 120_000_000)
        total_liabilities = total_current_liabilities + ltd

        common_stock = random.uniform(10_000_000, 30_000_000)
        total_equity = common_stock + running_retained[bu]

        rows.append({
            'business_unit_id': bu,
            'month': row['month'],
            'cash_and_equivalents': round(running_cash[bu], 2),
            'accounts_receivable': round(ar, 2),
            'inventory': round(inventory, 2),
            'other_current_assets': round(other_current, 2),
            'total_current_assets': round(total_current_assets, 2),
            'property_plant_equipment_net': round(ppe, 2),
            'total_assets': round(total_assets, 2),
            'accounts_payable': round(ap, 2),
            'short_term_debt': round(std, 2),
            'accrued_liabilities': round(accrued, 2),
            'total_current_liabilities': round(total_current_liabilities, 2),
            'long_term_debt': round(ltd, 2),
            'total_liabilities': round(total_liabilities, 2),
            'common_stock': round(common_stock, 2),
            'retained_earnings': round(running_retained[bu], 2),
            'total_equity': round(total_equity, 2),
        })
    return pd.DataFrame(rows)


def compute_ratios(income_df, balance_df):
    merged = income_df.merge(balance_df, on=['business_unit_id', 'month'])

    merged['current_ratio'] = (merged['total_current_assets'] / merged['total_current_liabilities']).round(3)
    merged['quick_ratio'] = ((merged['total_current_assets'] - merged['inventory']) / merged['total_current_liabilities']).round(3)
    merged['gross_margin_pct'] = (merged['gross_profit'] / merged['revenue'] * 100).round(2)
    merged['operating_margin_pct'] = (merged['operating_income'] / merged['revenue'] * 100).round(2)
    merged['net_margin_pct'] = (merged['net_income'] / merged['revenue'] * 100).round(2)
    merged['return_on_assets_pct'] = (merged['net_income'] / merged['total_assets'] * 100).round(2)
    merged['return_on_equity_pct'] = (merged['net_income'] / merged['total_equity'] * 100).round(2)
    merged['debt_to_equity'] = (merged['total_liabilities'] / merged['total_equity']).round(3)
    merged['debt_to_assets'] = (merged['total_liabilities'] / merged['total_assets']).round(3)
    merged['interest_coverage_ratio'] = (merged['operating_income'] / merged['interest_expense']).round(2)
    merged['inventory_turnover'] = (merged['cost_of_goods_sold'] / merged['inventory']).round(2)
    merged['asset_turnover'] = (merged['revenue'] / merged['total_assets']).round(3)

    return merged[[
        'business_unit_id', 'month',
        'current_ratio', 'quick_ratio',
        'gross_margin_pct', 'operating_margin_pct', 'net_margin_pct',
        'return_on_assets_pct', 'return_on_equity_pct',
        'debt_to_equity', 'debt_to_assets', 'interest_coverage_ratio',
        'inventory_turnover', 'asset_turnover'
    ]]


if __name__ == "__main__":
    print("Generating income statements...")
    income = generate_income_statement()
    income.to_csv("income_statement.csv", index=False)
    print(f"  {len(income):,} rows generated")

    print("Generating balance sheets...")
    balance = generate_balance_sheet(income)
    balance.to_csv("balance_sheet.csv", index=False)
    print(f"  {len(balance):,} rows generated")

    print("Computing financial ratios...")
    ratios = compute_ratios(income, balance)
    ratios.to_csv("financial_ratios.csv", index=False)
    print(f"  {len(ratios):,} rows computed")

    print("\nSample ratios for BU01, latest month:")
    sample = ratios[ratios['business_unit_id'] == 'BU01'].sort_values('month').tail(1)
    for col in sample.columns:
        print(f"  {col}: {sample[col].values[0]}")

    print("\nFinancial statements generated successfully.")