import re
import pandas as pd 
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--input_csv", type=str, required=True)
args = parser.parse_args()

input_csv = args.input_csv

df = pd.read_csv(input_csv)

print(df.head())

OUT_COLUMNS = ['First Name', 'Last Name', 'Email', 'Accepts Email Marketing', 'Default Address Company', 'Default Address Address1', 'Default Address Address2', 'Default Address City', 'Default Address Province Code', 'Default Address Country Code', 'Default Address Zip', 'Default Address Phone', 'Phone', 'Accepts SMS Marketing', 'Tags', 'Note', 'Tax Exempt']

output_df = pd.DataFrame(columns=OUT_COLUMNS)

def transform_row(row):
    shipping_phone = row['Shipping Phone'] if 'Shipping Phone' in row else ''
    billing_phone = row['Billing Phone'] if 'Billing Phone' in row else ''
    tags = 'Customer' if row['Order Count'] > 0 else ''
    return {
        'First Name': row['First Name'],
        'Last Name': row['Last Name'],
        'Email': row['Email'],
        'Accepts Email Marketing': row['Accepts Marketing'],
        'Default Address Company': '',
        'Default Address Address1': row['Shipping Address 1'],
        'Default Address Address2': row['Shipping Address 2'],
        'Default Address City': row['Shipping City'],
        'Default Address Province Code': row['Shipping Province/State'],
        'Default Address Country Code': row['Shipping Country'],
        'Default Address Zip': row['Shipping Zip'],
        'Default Address Phone': shipping_phone or billing_phone,
        'Phone': shipping_phone or billing_phone,
        'Accepts SMS Marketing': row['Accepts Marketing'],
        'Tags': tags,
        'Note': '',
        'Tax Exempt': '',
    }

output_df = df.apply(lambda row: transform_row(row), axis=1, result_type='expand')
output_df.to_csv(input_csv.replace('.csv', '_shopify.csv'), index=False)