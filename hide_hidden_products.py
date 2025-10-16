import pandas as pd 
import argparse

def forward_fill_visible(input_df):
    input_df['Visible'] = input_df.groupby('Product ID [Non Editable]')['Visible'].ffill()
    return input_df

def filter_hidden_products(input_df):
    input_df = forward_fill_visible(input_df)
    hidden_products_df = input_df[input_df['Visible'] == 'No']
    return hidden_products_df

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_csv", type=str, required=False)
    parser.add_argument("--reference_csv", type=str, required=False)

    args = parser.parse_args()

    if not hasattr(args, 'input_csv'):
        print("No input CSV provided, using default CSV")

    else:
        input_csv = args.input_csv
        reference_csv = args.reference_csv

    input_csv = 'products_Oct-07_02-37-45PM.csv'
    input_df = pd.read_csv(input_csv)
    # reference_df = pd.read_csv(reference_csv)


    hidden_products_df = filter_hidden_products(input_df)
    hidden_products_df.to_csv('hidden_products.csv', index=False)
    print(hidden_products_df)