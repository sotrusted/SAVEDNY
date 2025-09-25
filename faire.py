import pandas as pd

df = pd.read_excel('Faire_Blankets.xlsx')

def calculate_min_order_quantity(row):
    # calculate min order quantity for a total order price of 2000
    n = 2000 // row['Unit Retail Price']
    return n+1 

df['Min Order Quantity'] = df.apply(lambda row: calculate_min_order_quantity(row), axis=1)

current_title = ''
current_color = ''
for i, row in df.iterrows():
    if row['Product Name'] != current_title:
        current_title = ''.join(row['Product Name'].strip().split(' ')[:-1])
        sku = 1
    else:
        sku += 1

    product_size = row['Option 2 Value']
    if product_size == 'Throw':
        size = 'T'
    elif product_size == 'Queen':
        size = 'Q'
    elif product_size == 'King':
        size = 'K'
    else:
        size = ''
    
    if sku < 10:
        sku = f'0{sku}'
    elif sku < 100:
        sku = f'{sku}'
    else:
        sku = f'{sku}'
    sku = f'{current_title}{sku}{size}{current_color}'
    print(sku)
    df.at[i, 'SKU'] = sku

df.to_excel('Faire_Blankets_SKU.xlsx', index=False)