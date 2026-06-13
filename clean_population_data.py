"""
World Population Data Cleaning Script
Source: World Bank - World Development Indicators (SP.POP.TOTL)
"""

import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ── 1. LOAD RAW DATA ────────────────────────────────────────────────────────
print("=" * 60)
print("STEP 1: Loading raw data...")
raw_data = pd.read_excel(
    '/mnt/user-data/uploads/API_SP_POP_TOTL_DS2_en_excel_v2_281585.xls',
    sheet_name='Data',
    header=3
)
metadata = pd.read_excel(
    '/mnt/user-data/uploads/API_SP_POP_TOTL_DS2_en_excel_v2_281585.xls',
    sheet_name='Metadata - Countries'
)
print(f"  Raw data shape: {raw_data.shape}")
print(f"  Metadata shape: {metadata.shape}")

# ── 2. INITIAL INSPECTION ───────────────────────────────────────────────────
print("\nSTEP 2: Initial inspection...")
print(f"  Total rows: {len(raw_data)}")
print(f"  Columns: {len(raw_data.columns)}")
print(f"  Missing Country Name: {raw_data['Country Name'].isna().sum()}")
print(f"  Missing Country Code: {raw_data['Country Code'].isna().sum()}")

# ── 3. REMOVE BLANK ROWS ────────────────────────────────────────────────────
print("\nSTEP 3: Removing blank rows...")
df = raw_data.dropna(subset=['Country Name', 'Country Code']).copy()
print(f"  Rows after removing blanks: {len(df)}")

# ── 4. MERGE WITH METADATA ──────────────────────────────────────────────────
print("\nSTEP 4: Merging with country metadata...")
df = df.merge(
    metadata[['Country Code', 'Region', 'IncomeGroup', 'TableName']],
    on='Country Code',
    how='left'
)
print(f"  Rows after merge: {len(df)}")

# ── 5. SEPARATE COUNTRIES FROM AGGREGATES ───────────────────────────────────
print("\nSTEP 5: Separating countries from regional/global aggregates...")
df_countries = df[df['Region'].notna()].copy()
df_aggregates = df[df['Region'].isna()].copy()
print(f"  Individual countries: {len(df_countries)}")
print(f"  Aggregate regions/groups: {len(df_aggregates)}")

# ── 6. IDENTIFY YEAR COLUMNS ────────────────────────────────────────────────
year_cols = [c for c in df.columns if str(c).isdigit() and 1960 <= int(c) <= 2025]
print(f"\nSTEP 6: Year columns found: {year_cols[0]} to {year_cols[-1]} ({len(year_cols)} years)")

# ── 7. HANDLE MISSING VALUES ────────────────────────────────────────────────
print("\nSTEP 7: Checking missing values in year columns...")
missing_pct = df_countries[year_cols].isna().mean() * 100
print(f"  Years with >20% missing: {(missing_pct > 20).sum()}")
print(f"  Years with >50% missing: {(missing_pct > 50).sum()}")
print(f"  Most recent year (2024) missing: {df_countries['2024'].isna().sum()} countries")
print(f"  Year 2023 missing: {df_countries['2023'].isna().sum()} countries")

# Drop 2025 (almost all missing) and 2024 (many missing), keep through 2023
reliable_years = [c for c in year_cols if int(c) <= 2023]
print(f"  Keeping years: {reliable_years[0]} – {reliable_years[-1]}")

# ── 8. CREATE CLEAN DATASET ─────────────────────────────────────────────────
print("\nSTEP 8: Building clean dataset...")
keep_cols = ['Country Name', 'Country Code', 'Region', 'IncomeGroup'] + reliable_years
df_clean = df_countries[keep_cols].copy()

# Rename for clarity
df_clean.rename(columns={'Country Name': 'CountryName', 'Country Code': 'CountryCode'}, inplace=True)

print(f"  Clean dataset shape: {df_clean.shape}")
print(f"  Countries: {df_clean['CountryName'].nunique()}")
print(f"  Regions: {df_clean['Region'].nunique()}")
print(f"  Income groups: {df_clean['IncomeGroup'].nunique()}")

# ── 9. ADD DERIVED METRICS ──────────────────────────────────────────────────
print("\nSTEP 9: Adding derived metrics...")
df_clean['Pop_2023'] = df_clean['2023']
df_clean['Pop_2000'] = df_clean['2000']
df_clean['Pop_1990'] = df_clean['1990']
df_clean['Pop_1960'] = df_clean['1960']

df_clean['Growth_1960_2023_pct'] = ((df_clean['Pop_2023'] / df_clean['Pop_1960']) - 1) * 100
df_clean['Growth_2000_2023_pct'] = ((df_clean['Pop_2023'] / df_clean['Pop_2000']) - 1) * 100

df_clean['PopBracket_2023'] = pd.cut(
    df_clean['Pop_2023'],
    bins=[0, 1e6, 5e6, 10e6, 50e6, 100e6, 500e6, 2e9],
    labels=['<1M', '1-5M', '5-10M', '10-50M', '50-100M', '100-500M', '>500M']
)

# ── 10. QUALITY CHECKS ──────────────────────────────────────────────────────
print("\nSTEP 10: Quality checks...")
negative_pops = (df_clean[reliable_years] < 0).sum().sum()
print(f"  Negative population values: {negative_pops}")
duplicate_codes = df_clean['CountryCode'].duplicated().sum()
print(f"  Duplicate country codes: {duplicate_codes}")
print(f"  Null in Region: {df_clean['Region'].isna().sum()}")
print(f"  Null in IncomeGroup: {df_clean['IncomeGroup'].isna().sum()}")
print(f"  Countries with Pop_2023 data: {df_clean['Pop_2023'].notna().sum()}")

# ── 11. SAVE OUTPUTS ────────────────────────────────────────────────────────
print("\nSTEP 11: Saving cleaned files...")
df_clean.to_csv('/home/claude/population_clean.csv', index=False)
print("  Saved: population_clean.csv")

# Summary stats
summary = df_clean.groupby('Region').agg(
    Countries=('CountryCode', 'count'),
    Total_Pop_2023=('Pop_2023', 'sum'),
    Avg_Pop_2023=('Pop_2023', 'mean'),
    Avg_Growth_pct=('Growth_2000_2023_pct', 'mean')
).round(2).reset_index()
summary.to_csv('/home/claude/population_summary.csv', index=False)
print("  Saved: population_summary.csv")

print("\n" + "=" * 60)
print("DATA CLEANING COMPLETE")
print(f"  Final dataset: {len(df_clean)} countries × {len(df_clean.columns)} columns")
print(f"  Time span: 1960 – 2023 (64 years)")
print("=" * 60)
