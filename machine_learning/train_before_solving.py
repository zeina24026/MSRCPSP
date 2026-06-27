import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score,
    classification_report
)

from xgboost import XGBClassifier

# =====================
# Dataset
# =====================

df = pd.read_excel("final_dataset.xlsx")

# =====================
# Target
# =====================

le = LabelEncoder()

y = le.fit_transform(
    df["Difficulty Class"]
)

# =====================
# Features AVANT résolution
# =====================

X = df.drop(
    columns=[
        "Instance",
        "Difficulty Class",
        "Difficulty Score",
        "Convergence",
        "Makespan",
        "Execution Time (s)",
        "Iterations"
    ]
)

print(X.columns)

# =====================
# Split
# =====================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# =====================
# XGBoost
# =====================

model = XGBClassifier(
    n_estimators=300,
    learning_rate=0.05,
    max_depth=4,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    eval_metric="mlogloss"
)

model.fit(
    X_train,
    y_train
)

y_pred = model.predict(
    X_test
)

print("\nAccuracy :")
print(
    accuracy_score(
        y_test,
        y_pred
    )
)

print("\nClassification Report :")
print(
    classification_report(
        y_test,
        y_pred
    )
)