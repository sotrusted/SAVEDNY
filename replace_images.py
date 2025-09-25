import pandas as pd
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--broken_csv", type=str, required=True)
parser.add_argument("--input_csv", type=str, required=True)
args = parser.parse_args()

import_csv = args.input_csv
broken_csv = args.broken_csv

broken_df = pd.read_csv(broken_csv)
df = pd.read_csv(import_csv)

for index, row in broken_df.iterrows():
    print(f"Processing row {index}")
    key = row['Title'].strip()
    old_row = df.loc[df['Title'].str.strip() == key]
    images = old_row['Hosted Image URLs'].values[0]
    broken_df.at[index, 'Hosted Image URLs'] = images

broken_df.to_csv(broken_csv, index=False)