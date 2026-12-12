import pandas as pd

# Dataset path
DATA_PATH = "data/processed/air_quality.csv"

# Load dataset
df = pd.read_csv(DATA_PATH)

print("\n========== DATASET SHAPE ==========")
print(f"Rows: {df.shape[0]}")
print(f"Columns: {df.shape[1]}")

print("\n========== COLUMN NAMES ==========")
print(df.columns.tolist())

print("\n========== FIRST 5 ROWS ==========")
print(df.head())

print("\n========== DATA TYPES ==========")
print(df.dtypes)

print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

print("\n========== DUPLICATE ROWS ==========")
print(df.duplicated().sum())

print("\n========== CITY INFORMATION ==========")
if "city" in df.columns:
    print(df["city"].value_counts())

print("\n========== TARGET INFORMATION ==========")
target = "target_pm2_5_next_1h"

if target in df.columns:
    print("Target column found!")
    print(df[target].describe())
    print("Missing target values:", df[target].isnull().sum())
else:
    print("WARNING: Target column not found!")

print("\n========== TIMESTAMP INFORMATION ==========")
if "timestamp" in df.columns:
    print("Earliest:", df["timestamp"].min())
    print("Latest:", df["timestamp"].max())

print("\n========== INSPECTION COMPLETE ==========")