import pandas as pd

# Charger le dataset
df = pd.read_excel("final_dataset.xlsx")

# Vérification
print("Instances :", len(df))

# Quantiles
q1 = df["Difficulty Score"].quantile(0.33)
q2 = df["Difficulty Score"].quantile(0.66)

print("Q1 =", q1)
print("Q2 =", q2)


def classify(score):

    if score <= q1:
        return "Facile"

    elif score <= q2:
        return "Moyenne"

    else:
        return "Difficile"


# Recalcul
df["Difficulty Class"] = df["Difficulty Score"].apply(classify)

# Sauvegarde
df.to_excel(
    "final_dataset.xlsx",
    index=False
)

print("\nRépartition :")
print(df["Difficulty Class"].value_counts())

print("\nFichier mis à jour.")