import pandas as pd

# File paths
DATA_PATH = "data/processed/air_quality.csv"

TRAIN_PATH = "data/processed/train.csv"
TEST_PATH = "data/processed/test.csv"

# Load dataset
df = pd.read_csv(DATA_PATH)

# Convert timestamp into datetime
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Sort dataset chronologically
df = df.sort_values("timestamp").reset_index(drop=True)

# Get unique timestamps
unique_times = sorted(df["timestamp"].unique())

# Find 80% cutoff
split_index = int(len(unique_times) * 0.80)

split_time = unique_times[split_index]

# Split data chronologically
train_df = df[df["timestamp"] < split_time].copy()

test_df = df[df["timestamp"] >= split_time].copy()

# Save datasets
train_df.to_csv(TRAIN_PATH, index=False)
test_df.to_csv(TEST_PATH, index=False)

# Display results
print("========== SPLIT RESULTS ==========")

print("Total records:", len(df))
print("Training records:", len(train_df))
print("Testing records:", len(test_df))

print("\nTraining period:")
print(train_df["timestamp"].min())
print("to")
print(train_df["timestamp"].max())

print("\nTesting period:")
print(test_df["timestamp"].min())
print("to")
print(test_df["timestamp"].max())

print("\nSplit timestamp:", split_time)

print("\n========== CITY DISTRIBUTION ==========")
print("Training:")
print(train_df["city"].value_counts())

print("\nTesting:")
print(test_df["city"].value_counts())

print("\n========== OVERLAP CHECK ==========")
print(
    "Same timestamps in both sets:",
    len(set(train_df["timestamp"]) & set(test_df["timestamp"]))
)

print("\nTrain and test files saved successfully!")