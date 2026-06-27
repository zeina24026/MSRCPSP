import pandas as pd


# ==========
# FICHIERS
# ==========

group1 = "results/resultat-G1.xlsx"

ga = "results/results.xlsx"

output = "results/final_dataset.xlsx"


# ==========
# LECTURE
# ==========

df1 = pd.read_excel(group1)

df2 = pd.read_excel(ga)


# ==========
# NORMALISER
# ==========

df1["Instance"] = (
    df1["Instance"]
    .astype(str)
    .str.strip()
)

df2["Instance"] = (
    df2["Instance"]
    .astype(str)
    .str.strip()
)


# ==========
# FUSION
# ==========

merged = pd.merge(
    df1,
    df2,
    on="Instance",
    how="inner"
)


# ==========
# SAUVEGARDE
# ==========

merged.to_excel(
    output,
    index=False
)


print("\nFusion terminée")

print("Instances :", len(merged))

print("Sauvegardé :", output)