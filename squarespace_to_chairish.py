import pandas as pd

def transform_sqsp_to_chairish(row) -> dict:
    title = row.get('Title', '').strip()
    description = row.get('Description', '').strip()
    price = row.get('Price', '').strip()
    length = row.get('Length', '').strip()
    width = row.get('Width', '').strip()
    height = row.get('Height', '').strip()
    return {
        'Title': title,
        'Description': description,
        'Price': price,
        'Depth (in)': length,
        'Width (in)': width,
        'Height (in)': height,
    }

def squarespace_to_chairish(squarespace_csv, chairish_template_csv):
    squarespace_df = pd.read_csv(squarespace_csv)
    squarespace_df = squarespace_df[squarespace_df['Visible'] == 'Yes']

    chairish_df = pd.read_csv(chairish_template_csv)

    CHAIRISH_COLS = chairish_df.iloc[5].to_list()

    import_df = pd.DataFrame(columns=CHAIRISH_COLS)
    import_df.apply(lambda row: pd.Series(transform_sqsp_to_chairish(row), index=CHAIRISH_COLS), axis=1)
    

if __name__ == "__main__":
    squarespace_to_chairish('chairish-furniture-rows-sqsp.csv', 'SAVED New York Bulk Import - listings.csv')