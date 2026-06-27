import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from xgboost import XGBClassifier

from sklearn.metrics import accuracy_score, classification_report


# =====================
# Chargement dataset
# =====================

df = pd.read_excel("final_dataset.xlsx")


# =====================
# Encodage target
# =====================

le = LabelEncoder()
y = le.fit_transform(df["Difficulty Class"])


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
# Train / Test split
# =====================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# =====================
# RANDOM FOREST
# =====================

rf_model = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)

rf_model.fit(X_train, y_train)

y_pred_rf = rf_model.predict(X_test)

rf_accuracy = accuracy_score(y_test, y_pred_rf)

print("\n==================== RANDOM FOREST ====================")
print("Accuracy:", rf_accuracy)
print(classification_report(y_test, y_pred_rf))


# =====================
# GRADIENT BOOSTING
# =====================

gb_model = GradientBoostingClassifier(
    n_estimators=200,
    learning_rate=0.1,
    random_state=42
)

gb_model.fit(X_train, y_train)

y_pred_gb = gb_model.predict(X_test)

gb_accuracy = accuracy_score(y_test, y_pred_gb)

print("\n==================== GRADIENT BOOSTING ====================")
print("Accuracy:", gb_accuracy)
print(classification_report(y_test, y_pred_gb))


# =====================
# XGBOOST
# =====================

xgb_model = XGBClassifier(
    n_estimators=300,
    learning_rate=0.05,
    max_depth=4,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    eval_metric='mlogloss'
)

xgb_model.fit(X_train, y_train)

y_pred_xgb = xgb_model.predict(X_test)

xgb_accuracy = accuracy_score(y_test, y_pred_xgb)

print("\n==================== XGBOOST ====================")
print("Accuracy:", xgb_accuracy)
print(classification_report(y_test, y_pred_xgb))


# =====================
# SVM (avec scaling)
# =====================

scaler = StandardScaler()

X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

svm_model = SVC(
    kernel='rbf',
    C=10,
    gamma='scale',
    random_state=42
)

svm_model.fit(X_train_scaled, y_train)

y_pred_svm = svm_model.predict(X_test_scaled)

svm_accuracy = accuracy_score(y_test, y_pred_svm)

print("\n==================== SVM ====================")
print("Accuracy:", svm_accuracy)
print(classification_report(y_test, y_pred_svm))


# =====================
# COMPARAISON FINALE
# =====================

print("\n==================== COMPARISON ====================")

results = {
    "Random Forest": rf_accuracy,
    "Gradient Boosting": gb_accuracy,
    "XGBoost": xgb_accuracy,
    "SVM": svm_accuracy
}

for model, acc in results.items():
    print(f"{model}: {acc:.3f}")



comparison = pd.DataFrame({
    "Model": ["Random Forest", "Gradient Boosting", "XGBoost", "SVM"],
    "Accuracy": [
        rf_accuracy,
        gb_accuracy,
        xgb_accuracy,
        svm_accuracy
    ],
    "Precision": [
        precision_score(y_test, y_pred_rf, average="macro"),
        precision_score(y_test, y_pred_gb, average="macro"),
        precision_score(y_test, y_pred_xgb, average="macro"),
        precision_score(y_test, y_pred_svm, average="macro")
    ],
    "Recall": [
        recall_score(y_test, y_pred_rf, average="macro"),
        recall_score(y_test, y_pred_gb, average="macro"),
        recall_score(y_test, y_pred_xgb, average="macro"),
        recall_score(y_test, y_pred_svm, average="macro")
    ],
    "F1-score": [
        f1_score(y_test, y_pred_rf, average="macro"),
        f1_score(y_test, y_pred_gb, average="macro"),
        f1_score(y_test, y_pred_xgb, average="macro"),
        f1_score(y_test, y_pred_svm, average="macro")
    ]
})

print("\n===== COMPARISON TABLE =====")
print(comparison)

comparison.to_excel("model_comparison.xlsx", index=False)
print("\nFichier créé : model_comparison.xlsx")






importance = pd.DataFrame({
    "Feature": X.columns,
    "Importance": rf_model.feature_importances_
})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

print("\n===== FEATURE IMPORTANCE =====")

print(importance.head(15))

importance.to_excel(
    "feature_importance.xlsx",
    index=False
)

plt.figure(figsize=(10, 6))

plt.barh(
    importance["Feature"][:15],
    importance["Importance"][:15]
)

plt.xlabel("Importance")
plt.title("Random Forest Feature Importance")

plt.tight_layout()
plt.show()

print("Fichier créé : feature_importance.xlsx")




import shap

explainer = shap.TreeExplainer(rf_model)

shap_values = explainer.shap_values(X_test)

shap.summary_plot(
    shap_values,
    X_test,
    feature_names=X.columns
)