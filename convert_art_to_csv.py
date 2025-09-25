import pandas as pd
import numpy as np
import re
import requests

# Read the template CSV to get the column structure
csv_file = 'cibelle.csv'
template_df = pd.read_csv(csv_file)
columns = template_df.columns

# Read the art products CSV
art_file = 'Copy of SAVED_Product Information for Web - Transformed_Squarespace_Product_List_CSV_Price_Adjusted copy.csv'
art_df = pd.read_csv(art_file, header=None)
art_df.columns = ['Title', 'Empty', 'Description', 'Price', 'Image_URL']

# Helper function to convert cm to inches and format measurement string
def convert_measurements(description):
    if pd.isna(description):
        return ''
    # Extract numbers from the string (assuming format "60 x 50 cm")
    numbers = re.findall(r'\d+', description)
    if len(numbers) >= 2:
        # Convert cm to inches (1 cm = 0.393701 inches)
        width_cm = float(numbers[0])
        height_cm = float(numbers[1])
        width_inches = round(width_cm * 0.393701, 1)
        height_inches = round(height_cm * 0.393701, 1)
        return f"<ul><li>Oil on Canvas</li><li>{width_inches}\" x {height_inches}\"</li></ul>"
    return "<ul><li>Oil on Canvas</li></ul>"

# Helper function to create valid product URL
def create_product_url(text):
    if not text:
        return ''
    # Extract the main title before the year
    main_title = text.split(',')[0].strip()
    # Convert to lowercase
    url = main_title.lower()
    # Replace special characters and spaces with hyphens
    url = re.sub(r'[^a-z0-9-]', '-', url)
    # Remove accents
    url = url.encode('ascii', 'ignore').decode('ascii')
    # Replace multiple hyphens with single hyphen
    url = re.sub(r'-+', '-', url)
    # Remove leading and trailing hyphens
    url = url.strip('-')
    return url

# Helper function to get the final Dropbox URL after redirects
def get_final_dropbox_url(url):
    if pd.isna(url):
        return ''
    try:
        # Replace dl=0 with raw=1
        raw_url = url.replace('dl=0', 'raw=1')
        # Follow redirects to get the final URL
        response = requests.get(raw_url, allow_redirects=True)
        return response.url
    except Exception as e:
        print(f"Error processing URL {url}: {e}")
        return ''

# Create a new DataFrame with the same columns as cibelle.csv
output_df = pd.DataFrame(columns=columns)

# Set default values for all rows
default_values = {
    'Product Type [Non Editable]': 'PHYSICAL',
    'Product Page': 'shop',
    'Visible': 'Yes',
    'On Sale': 'No',
    'Stock': 'Unlimited',
    'Categories': '/art-antiques',
    'Tags': 'art',
    'SKU': '',  # Explicitly set SKU to empty

}

# First, create the base DataFrame with the number of rows we need
num_rows = len(art_df)
output_df = pd.DataFrame([default_values for _ in range(num_rows)])

if __name__ == "__main__":
    print("Processing image URLs (this may take a moment)...")

    # Map art columns to template columns
    for idx, row in art_df.iterrows():
        try:
            title = row['Title'].strip()
            
            # Extract measurements
            numbers = re.findall(r'\d+', row['Description'])
            if len(numbers) >= 2:
                width_cm = float(numbers[0])
                height_cm = float(numbers[1])
                width_inches = round(width_cm * 0.393701, 1)
                height_inches = round(height_cm * 0.393701, 1)
            else:
                width_inches = height_inches = ''
            
            # Map the data
            output_df.at[idx, 'Product URL'] = create_product_url(title)
            output_df.at[idx, 'Title'] = title
            output_df.at[idx, 'Description'] = convert_measurements(row['Description'])
            output_df.at[idx, 'Length'] = str(width_inches)  # Using width as length
            output_df.at[idx, 'Width'] = str(height_inches)  # Using height as width
            output_df.at[idx, 'Price'] = re.sub(r'[^\d.]', '', row['Price'].strip())
            
            # Get the final Dropbox URL
            print(f"Processing image for {title}...")
            final_url = get_final_dropbox_url(row['Image_URL'])
            output_df.at[idx, 'Hosted Image URLs'] = final_url
            
        except Exception as e:
            print(f"Error processing row {idx}: {e}")
            continue

    # Add all columns from template to ensure correct structure
    for col in columns:
        if col not in output_df.columns:
            output_df[col] = ''

    # Ensure the columns are in the same order as the template
    output_df = output_df.reindex(columns=columns)

    # Remove rows with empty titles
    output_df = output_df[output_df['Title'] != ''].reset_index(drop=True)

    # Save to new CSV
    output_file = 'new_art_inventory.csv'
    output_df.to_csv(output_file, index=False)

    print(f"\nCreated new CSV file: {output_file}")
    print(f"Number of products processed: {len(output_df)}")
    print("\nProducts and their details:")
    for idx, row in output_df.iterrows():
        print(f"\n{row['Title']}:")
        print(f"URL: {row['Product URL']}")
        print(f"Price: ${row['Price']}")
        print(f"Description: {row['Description']}")
        print(f"Image: {row['Hosted Image URLs']}") 