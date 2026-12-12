
import pandas as pd
from ml.preprocessing import build_preprocessor

# Load datasets
train_df = pd.read_csv("data/processed/train.csv")
test_df = pd.read_csv("data/processed/test.csv")

# Remove unwanted columns
drop_columns = [
    "timestamp",
    "target_pm2_5_next_1h",
    "pm2_5_outlier"
]

X_train = train_df.drop(columns=drop_columns)
X_test = test_df.drop(columns=drop_columns)

# Create preprocessor
preprocessor = build_preprocessor(X_train)

# Fit on training data
X_train_processed = preprocessor.fit_transform(X_train)

# Transform testing data
X_test_processed = preprocessor.transform(X_test)

# Display results
print("Training shape:", X_train_processed.shape)
print("Testing shape:", X_test_processed.shape)

print("\nMissing values after preprocessing:")
print("Training:", pd.isna(X_train_processed).sum())
print("Testing:", pd.isna(X_test_processed).sum())

print("\nPreprocessing test completed successfully!")
