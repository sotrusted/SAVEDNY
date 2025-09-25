import pandas as pd
import numpy as np
import re

# Read the template CSV to get the column structure
csv_file = 'cibelle.csv'
template_df = pd.read_csv(csv_file)
columns = template_df.columns

# Read the XLSX file
xlsx_file = 'ALLINFOS NEW BAGS LES MALLETIERS FOR NY.xlsx'
new_df = pd.read_excel(xlsx_file)

# Read the image URLs file
with open('lm125.txt', 'r') as f:
    image_urls = f.read().splitlines()

# Create a dictionary to store image URLs by product name
product_images = {}
for url in image_urls:
    if not url.strip():  # Skip empty lines
        continue
    # Extract product name from URL
    parts = url.split('/')
    if len(parts) >= 2:
        product_folder = parts[-2] if url.endswith('.jpg') else parts[-1]
        # If it's a product folder (contains underscore)
        if '_' in product_folder:
            # Get the product name part after the number prefix
            product_key = product_folder.split('_', 1)[1].lower()
            # Clean up the key
            product_key = product_key.replace('-', ' ').replace('_', ' ')
            if product_key not in product_images:
                product_images[product_key] = []
            product_images[product_key].append(url)

print("Available image folders:", list(product_images.keys()))

# Helper function to safely convert to string
def safe_str(value):
    if pd.isna(value):
        return ''
    return str(value).strip()

# Helper function to clean price
def clean_price(price):
    if pd.isna(price):
        return ''
    # Convert to string and clean up
    price_str = str(price).strip()
    # Remove all non-digit characters except decimal point
    price_str = re.sub(r'[^\d,.]', '', price_str)
    # Replace comma with decimal point if it exists
    price_str = price_str.replace(',', '.')
    try:
        # Convert to float and back to string to ensure proper format
        return str(float(price_str))
    except:
        return ''

# Helper function to create valid product URL
def create_product_url(text):
    if not text:
        return ''
    # Convert to lowercase
    url = text.lower()
    # Replace special characters and spaces with hyphens
    url = re.sub(r'[^a-z0-9-]', '-', url)
    # Remove accents
    url = url.encode('ascii', 'ignore').decode('ascii')
    # Replace multiple hyphens with single hyphen
    url = re.sub(r'-+', '-', url)
    # Remove leading and trailing hyphens
    url = url.strip('-')
    return url

# Helper function to normalize text for comparison
def normalize_text(text):
    text = text.lower()
    text = text.replace('-', ' ').replace('_', ' ')
    text = re.sub(r'\s+', ' ', text)  # Replace multiple spaces with single space
    # Remove common words that might differ between names
    text = text.replace(' sac ', ' ').replace(' bag ', ' ')
    text = text.replace(' cm ', ' ').replace(' mm ', ' ')
    text = text.strip()
    return text

# Helper function to find matching image URLs
def find_matching_images(brand, name):
    # Normalize the product name
    name = normalize_text(name)
    brand = normalize_text(brand)
    
    # Create variations of the product name
    variations = [
        name,
        f"{brand} {name}",
        name.replace("sac ", ""),
        name.replace("bag ", "")
    ]
    
    # Add specific variations for known products
    if 'birkin' in name.lower():
        variations.extend([
            'birkin 30 noir',
            'birkin noir',
            'hermes birkin'
        ])
    elif 'kelly' in name.lower():
        variations.extend([
            'kelly rose',
            'hermes kelly'
        ])
    elif '2.55' in name:
        variations.extend([
            'chanel 2,55 gris',
            'chanel 2.55',
            '2.55 gris'
        ])
    elif 'boy' in name.lower():
        variations.extend([
            'chanel sac boy noir',
            'boy noir'
        ])
    elif 'keepall' in name.lower():
        variations.extend([
            'louisvuitton keepall yoyoi eclipse',
            'keepall yoyoi'
        ])
    
    # Try each variation
    for variation in variations:
        for key in product_images:
            if variation in key or key in variation:
                return ' '.join(product_images[key])
            # Try matching parts
            variation_parts = set(variation.split())
            key_parts = set(key.split())
            if len(variation_parts.intersection(key_parts)) >= 2:  # Match if at least 2 words match
                return ' '.join(product_images[key])
    return ''

# Set default values for all rows
default_values = {
    'Product Type [Non Editable]': 'PHYSICAL',
    'Product Page': 'shop',
    'Visible': 'Yes',
    'On Sale': 'No',
    'Stock': 'Unlimited',
    'Categories': '/les-malletiers',
    'Tags': 'les-malletiers',
    'SKU': ''  # Explicitly set SKU to empty
}

# First, create the base DataFrame with the number of rows we need
num_rows = len(new_df)
output_df = pd.DataFrame([default_values for _ in range(num_rows)])

# Map XLSX columns to template columns
for idx, row in new_df.iterrows():
    try:
        # Create product URL from name
        name = safe_str(row['NAME'])
        brand = safe_str(row['MARQUE'])
        
        if name:
            product_url = create_product_url(f"{brand} {name}")
            title = f"{brand} {name}".strip()
            
            # Find matching images
            image_urls = find_matching_images(brand, name)
        else:
            product_url = ''
            title = ''
            image_urls = ''
        
        # Map the data
        output_df.at[idx, 'Product URL'] = product_url
        output_df.at[idx, 'Title'] = title
        output_df.at[idx, 'Description'] = safe_str(row['TEXTES EN ANGLAIS'])
        output_df.at[idx, 'Price'] = clean_price(row['PRICE USD'])
        output_df.at[idx, 'Option Name 1'] = 'Color'
        output_df.at[idx, 'Option Value 1'] = safe_str(row['COLOR'])
        output_df.at[idx, 'Hosted Image URLs'] = image_urls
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
output_file = 'new_allinfo_inventory.csv'
output_df.to_csv(output_file, index=False)

print(f"\nCreated new CSV file: {output_file}")
print(f"Number of products processed: {len(output_df)}")
print("\nProducts and their URLs:")
for idx, row in output_df.iterrows():
    print(f"\n{row['Title']}:")
    print(f"URL: {row['Product URL']}")
    if row['Hosted Image URLs']:
        urls = row['Hosted Image URLs'].split()
        print(f"✓ Has {len(urls)} images")
    else:
        print("✗ No images found") 