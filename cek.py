import pandas as pd
df = pd.read_csv("weatherHistory.csv")
print(len(df))
print(df[["Formatted Date", "Temperature (C)"]].head())