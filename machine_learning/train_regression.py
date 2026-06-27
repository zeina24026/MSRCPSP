import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from sklearn.preprocessing import StandardScaler

from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor
)

from sklearn.svm import SVR

from xgboost import XGBRegressor


# =====================
# Dataset
# =====================

df = pd.read_excel("final_dataset.xlsx")


# =====================
# Target
# =====================

y = df["Difficulty Score"]


# =====================
# Features
# =====================

X = df.drop(
    columns=[
        "Instance",
        "Difficulty Class",
        "Difficulty Score",
        "Convergence"
    ]
)

print(X.dtypes)


# =====================
# Train/Test
# =====================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)


# =====================
# Fonction d'évaluation
# =====================

def evaluate_model(name, model, X_test, y_test):

    y_pred = model.predict(X_test)

    mae = mean_absolute_error(
        y_test,
        y_pred
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            y_pred
        )
    )

    r2 = r2_score(
        y_test,
        y_pred
    )

    print(f"\n===== {name} =====")
    print(f"MAE  : {mae:.4f}")
    print(f"RMSE : {rmse:.4f}")
    print(f"R²   : {r2:.4f}")

    return mae, rmse, r2


# =====================
# Random Forest
# =====================

rf = RandomForestRegressor(
    n_estimators=200,
    random_state=42
)

rf.fit(X_train, y_train)

rf_mae, rf_rmse, rf_r2 = evaluate_model(
    "Random Forest",
    rf,
    X_test,
    y_test
)


# =====================
# Gradient Boosting
# =====================

gb = GradientBoostingRegressor(
    n_estimators=200,
    learning_rate=0.1,
    random_state=42
)

gb.fit(X_train, y_train)

gb_mae, gb_rmse, gb_r2 = evaluate_model(
    "Gradient Boosting",
    gb,
    X_test,
    y_test
)


# =====================
# XGBoost
# =====================

xgb = XGBRegressor(
    n_estimators=300,
    learning_rate=0.05,
    max_depth=4,
    random_state=42
)

xgb.fit(X_train, y_train)

xgb_mae, xgb_rmse, xgb_r2 = evaluate_model(
    "XGBoost",
    xgb,
    X_test,
    y_test
)


# =====================
# SVR
# =====================

scaler = StandardScaler()

X_train_scaled = scaler.fit_transform(
    X_train
)

X_test_scaled = scaler.transform(
    X_test
)

svr = SVR(
    kernel="rbf",
    C=10
)

svr.fit(
    X_train_scaled,
    y_train
)

svr_pred = svr.predict(
    X_test_scaled
)

svr_mae = mean_absolute_error(
    y_test,
    svr_pred
)

svr_rmse = np.sqrt(
    mean_squared_error(
        y_test,
        svr_pred
    )
)

svr_r2 = r2_score(
    y_test,
    svr_pred
)

print("\n===== SVR =====")
print(f"MAE  : {svr_mae:.4f}")
print(f"RMSE : {svr_rmse:.4f}")
print(f"R²   : {svr_r2:.4f}")


# =====================
# Tableau final
# =====================

results = pd.DataFrame({
    "Model": [
        "Random Forest",
        "Gradient Boosting",
        "XGBoost",
        "SVR"
    ],
    "MAE": [
        rf_mae,
        gb_mae,
        xgb_mae,
        svr_mae
    ],
    "RMSE": [
        rf_rmse,
        gb_rmse,
        xgb_rmse,
        svr_rmse
    ],
    "R2": [
        rf_r2,
        gb_r2,
        xgb_r2,
        svr_r2
    ]
})

print("\n===== COMPARISON =====")
print(results)

results.to_excel(
    "regression_comparison.xlsx",
    index=False
)

print("\nFichier créé : regression_comparison.xlsx")