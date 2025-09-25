import pandas as pd
categories_to_modify = ['/les-malletiers', '/les-malletiers/bags']
inventory_file = 'products_Aug-14_07-55-21PM.csv'

def get_category_rows(inventory_file, categories):

    inv_df = pd.read_csv(inventory_file)
    # Use boolean indexing to filter rows where Categories column is in the categories list
    category_rows = inv_df[inv_df['Categories'].isin(categories)]
    return category_rows


def modify_category_prices(inventory_file, categories, ratio):
    rows = get_category_rows(inventory_file, categories)
    print(rows['Price'].dtype)
    print(rows['Price'])
    rows['Price'] = rows['Price'].astype(float) * ratio
    rows['Price'] = ((rows['Price'] / 5 ).round(0) + 1) * 5
    print(rows['Price'])
    return rows


if __name__ == "__main__":
    rows = modify_category_prices(inventory_file, categories_to_modify, 1.16 * 1.1)
    print(rows.shape)
    print(rows.head())
    print(rows['Price'])
    rows.to_csv('products_Aug-14_07-55-21PM_modified.csv', index=False)