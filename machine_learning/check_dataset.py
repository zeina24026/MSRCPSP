import pandas as pd

df = pd.read_excel("final_dataset.xlsx")

print(df["Difficulty Class"].value_counts())