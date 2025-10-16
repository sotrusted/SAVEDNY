import pandas as pd
import json
import os       
import argparse
import numpy as np
import re
import requests
import regex as re
import logging
from tqdm import tqdm
from datetime import datetime

from convert_art_to_csv import create_product_url, get_final_dropbox_url

class MissingColumnError(Exception):
    def __init__(self, column):
        self.column = column
        super().__init__(f"Column {column} is missing")

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('shopify_spreadsheet_import.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

shopify_columns = ['Handle', 'Title', 'Body (HTML)', 'Vendor',
       'Product Category', 'Type', 'Tags', 'Published', 'Option1 Name',
       'Option1 Value', 'Option1 Linked To', 'Option2 Name', 'Option2 Value',
       'Option2 Linked To', 'Option3 Name', 'Option3 Value',
       'Option3 Linked To', 'Variant SKU', 'Variant Grams',
       'Variant Inventory Tracker', 'Variant Inventory Qty',
       'Variant Inventory Policy', 'Variant Fulfillment Service',
       'Variant Price', 'Variant Compare At Price',
       'Variant Requires Shipping', 'Variant Taxable',
       'Unit Price Total Measure', 'Unit Price Total Measure Unit',
       'Unit Price Base Measure', 'Unit Price Base Measure Unit',
       'Variant Barcode', 'Image Src', 'Image Position', 'Image Alt Text',
       'Gift Card', 'SEO Title', 'SEO Description',
       'Bedding size (product.metafields.shopify.bedding-size)',
       'Care instructions (product.metafields.shopify.care-instructions)',
       'Color (product.metafields.shopify.color-pattern)',
       'Decoration material (product.metafields.shopify.decoration-material)',
       'Fabric (product.metafields.shopify.fabric)',
       'Style (product.metafields.shopify.style)', 
       'Dimensions (product.metafields.custom.dimensions)', 'Variant Image',
       'Variant Weight Unit', 'Variant Tax Code', 'Cost per item', 'Status']

# Set default values for all rows
default_values = {
    'Variant Qty': 1,
    'Variant Inventory Policy': 'deny',
    'Variant Fulfillment Service': 'manual',
    'Variant Requires Shipping': 'TRUE',
    'Variant Taxable': 'TRUE',
    'Variant Weight Unit': 'lb',
    'Gift Card': 'FALSE',
    'Unit Price Total Measure': '',
    'Unit Price Total Measure Unit': '',
    'Published': True,
    'Status': 'active',
    'Vendor': 'Imported',
}

# Create measurements 
def create_measurements(measurements: str):
    logger.debug(f"Processing measurements: '{measurements}'")
    if pd.isna(measurements):
        logger.debug("Measurements is NaN, returning empty dimensions")
        return {"length": "", "width": "", "height": ""}
    
    # Extract numbers from the string (assuming possible formats "60 x 50 cm" or "50 x 60" or "60 w x 40 l x 30 h" )
    # or "40length x 30width x 20height" or "40 length x 30 width x 20 height" with w and l and h being width, length, and height
    # and some missing specs
    specs = measurements.split("x")
    default_dimensions = ('length', 'width', 'height')
    dimensions = {}
    
    logger.debug(f"Split measurements into {len(specs)} specs: {specs}")
    
    for i, spec in enumerate(specs):
        spec = spec.strip()
        logger.debug(f"Processing spec {i}: '{spec}'")
        
        if "w" in spec:
            width = spec.split("w")[0]
            width = re.sub(r'[^0-9.]', '', width)
            dimensions['width'] = width
            logger.debug(f"Found width: {width}")
        elif "l" in spec:
            length = spec.split("l")[0]
            length = re.sub(r'[^0-9.]', '', length)
            dimensions['length'] = length
            logger.debug(f"Found length: {length}")
        elif "h" in spec:
            height = spec.split("h")[0]
            height = re.sub(r'[^0-9.]', '', height)
            dimensions['height'] = height
            logger.debug(f"Found height: {height}")
        elif "length" in spec:
            length = spec.split("length")[0]
            length = re.sub(r'[^0-9.]', '', length)
            dimensions['length'] = length
            logger.debug(f"Found length (full word): {length}")
        elif "width" in spec:
            width = spec.split("width")[0]
            width = re.sub(r'[^0-9.]', '', width)
            dimensions['width'] = width
            logger.debug(f"Found width (full word): {width}")
        elif "height" in spec:
            height = spec.split("height")[0]
            height = re.sub(r'[^0-9.]', '', height)
            dimensions['height'] = height
            logger.debug(f"Found height (full word): {height}")
        else:
            if i < len(default_dimensions):
                dimension_name = default_dimensions[i]
                dimension_value = re.sub(r'[^0-9.]', '', spec)
                dimensions[dimension_name] = dimension_value
                logger.debug(f"Using default dimension {dimension_name}: {dimension_value}")
    
    # Ensure all dimensions are present
    for dimension in default_dimensions:
        if dimension not in dimensions:
            dimensions[dimension] = ""
            logger.debug(f"Added empty {dimension}")
    
    logger.debug(f"Final dimensions: {dimensions}")
    dimensions = '; '.join([f'{v}in' for v in dimensions.values() if v != ''])
    return dimensions


def clean_price(price: str) -> float:
    if type(price) == float:
        return price
    if pd.isna(price) or price == '':
        return ''
    return float(re.sub(r'[^\d.]', '', price.strip()))


def clean_spreadsheet(excel_in: str) -> dict:
    in_df = pd.read_excel(excel_in)
    in_df = in_df.fillna('')

    print('in_df.head()', in_df.head())
    print('in_df.columns', in_df.columns)

    columns = in_df.columns
    assert 'Title' in columns
    assert 'Price' in columns
    assert 'Hosted Image URLs' in columns
    assert 'Type' in columns
    assert 'Serial Number' in columns
    assert 'Dimensions' in columns

    if 'Description' not in columns:
        in_df['Description'] = ''

    # Keep rows up to first row with empty serial number or title
    first_bad_row = in_df[(in_df['Serial Number'] == '') | (in_df['Title'] == ' ')]
    if first_bad_row.empty:
        return in_df

    first_bad_row = first_bad_row.index[0]
    in_df = in_df.iloc[:first_bad_row]

    return in_df

# Helper function to get the final Dropbox URL after redirects
def get_final_dropbox_url(url, s: requests.Session):
    if pd.isna(url):
        return ''
    try:
        # Replace dl=0 with raw=1
        raw_url = url.replace('dl=0', 'raw=1')
        # Follow redirects to get the final URL
        response = s.get(raw_url, allow_redirects=True)
        return response.url
    except Exception as e:
        print(f"Error processing URL {url}: {e}")
        return ''

class ShopifyImporter:
    def __init__(self, input_file: str, output_file: str, clear_urls_store: bool, temporary_prices: bool):
        self.input_file = input_file
        self.output_file = output_file
        self.s = requests.Session()
        self.df = clean_spreadsheet(self.input_file)
        # Create n rows of default values
        num_rows = len(self.df)
        self.output_df = pd.DataFrame([default_values for _ in range(num_rows)])

        self.urls_store_url = 'urls.json'
        self.clear_urls_store = clear_urls_store
        self.urls_store = self.load_urls_store()

        self.temporary_prices = temporary_prices

    def load_urls_store(self):
        if self.clear_urls_store:
            return {}
        logger.info('Loading urls store from', self.urls_store_url)
        if os.path.exists(self.urls_store_url):
            with open(self.urls_store_url, 'r') as f:
                return json.load(f)
        return {}

    def check_spreadsheet(self) -> bool:
        if not 'Title' in self.df.columns:
            logger.error("Title column is missing")
            return False
        if not 'Price' in self.df.columns:
            logger.error("Price column is missing")
            return False
        if not 'Hosted Image URLs' in self.df.columns:
            logger.error("Hosted Image URLs column is missing")
            return False
        
        if not 'Description' in self.df.columns:
            logger.error("Description column is missing")
            return False

        if not 'Type' in self.df.columns:
            logger.error("Type column is missing")
            return False
        if not 'Serial Number' in self.df.columns:
            logger.error("Serial Number column is missing")
            return False
        if not 'Dimensions' in self.df.columns:
            logger.error("Dimensions column is missing")
            return False
        for idx, row in self.df.iterrows():
            if not row['Title']:
                logger.error(f"Row {idx} has empty title")
                return False
            if not row['Price']:
                logger.error(f"Row {idx} has empty price")
                return False

            if not row['Hosted Image URLs']:
                logger.error(f"Row {idx} has empty Hosted Image URLs")
            else:
                images = row['Hosted Image URLs'].split()
                if not images:
                    logger.error(f"Row {idx} has empty Hosted Image URLs")
                    return False
                for image in images:
                    is_valid = re.match(r'https://www.dropbox.com/s/[^/]+/.+', image)
                    if not is_valid:
                        logger.error(f"Row {idx} has invalid Hosted Image URLs: {image}")
                        return False
            
            return True
    
    def import_rows(self, excel_in: str, csv_out: str) -> pd.DataFrame:
        start_time = datetime.now()
        logger.info(f"Starting furniture import from {excel_in} to {csv_out}")
        
        try:


            logger.info(f"{self.df.head()}")
            num_rows = len(self.df)
            logger.info(f"Loaded {num_rows} rows from input CSV")

            # Initialize statistics
            stats = {
                'total_rows': num_rows,
                'processed_successfully': 0,
                'failed_rows': 0,
                'empty_titles': 0,
                'missing_columns': []
            }
            logger.info(f"Creating output dataframe with columns: {shopify_columns}")
            output_df = pd.DataFrame(columns=shopify_columns)


            logger.info("Starting row processing with progress tracking...")
            output_idx = 0
            for idx, row in tqdm(self.df.iterrows(), total=num_rows, desc="Processing furniture items"):
                output_idx += 1
                try:
                    logger.debug(f"Processing row {idx}: {row.get('Title', 'No Title')}")
                    row_out = self.process_row(row)

                    # Check for required columns
                    required_columns = ['Title', 'Body (HTML)', 'Type', 'Image Src', 'Handle']
                    missing_cols = [col for col in required_columns if col not in row_out or pd.isna(row_out[col])]
                    if missing_cols:
                        stats['missing_columns'].extend(missing_cols)
                        logger.warning(f"Row {idx} missing columns: {missing_cols}")

                    images = row_out['Image Src'].split()
                    
                    output_df.at[output_idx, 'Title'] = row_out['Title']
                    output_df.at[output_idx, 'Handle'] = row_out['Handle']
                    output_df.at[output_idx, 'Body (HTML)'] = row_out['Body (HTML)']
                    output_df.at[output_idx, 'Variant Price'] = row_out['Variant Price'] if not self.temporary_prices else row_out['Variant Price'] or 100
                    output_df.at[output_idx, 'Image Src'] = images[0]
                    output_df.at[output_idx, 'Image Position'] = row_out['Image Position']
                    output_df.at[output_idx, 'Image Alt Text'] = row_out['Image Alt Text']
                    output_df.at[output_idx, 'Type'] = row_out['Type']
                    output_df.at[output_idx, 'Variant SKU'] = row_out['Variant SKU']
                    output_df.at[output_idx, 'Dimensions (product.metafields.custom.dimensions)'] = row_out['Dimensions (product.metafields.custom.dimensions)']

                    logger.debug(f"Filling default values for row {idx}")
                    for col in default_values:
                        if col == 'Status' and self.temporary_prices:
                            output_df.at[output_idx, col] = 'draft'
                        else:
                            output_df.at[output_idx, col] = default_values[col]
                    
                    stats['processed_successfully'] += 1
                    logger.debug(f"Successfully processed row {output_idx}")

                    logger.debug(f"Adding rows for {len(images[1:])} additional images")
                    for i, image in enumerate(images[1:]):
                        output_idx += 1
                        output_df.at[output_idx, 'Handle'] = row_out['Handle']
                        output_df.at[output_idx, 'Image Src'] = image
                        output_df.at[output_idx, 'Image Position'] = i+2
                    
                except MissingColumnError as e:
                    stats['failed_rows'] += 1
                    logger.error(f"Error processing row {idx}: {e.column} is missing", exc_info=True)
                    print(row)
                    continue

                except Exception as e:
                    stats['failed_rows'] += 1
                    logger.error(f"Error processing row {idx}: {e}", exc_info=True)
                    print(row)
                    continue
            
            print('output_df.columns', output_df.columns)
            print('shopify_columns', shopify_columns)
            # Fill missing columns
            logger.info("Filling missing columns...")
            for col in shopify_columns:
                if col not in output_df.columns:
                    output_df[col] = ''
                    logger.debug(f"Added missing column: {col}")
            
            output_df = output_df.reindex(columns=shopify_columns)
            
            # Filter out rows with empty titles
            initial_count = len(output_df)
            output_df = output_df[output_df['Title'] != ''].reset_index(drop=True)
            logger.info(f"Filtered out {initial_count - len(output_df)} rows with empty titles")
            
            # Save to CSV
            output_df.to_csv(csv_out, index=False)
            logger.info(f"Saved {len(output_df)} rows to {csv_out}")
            
            # Print summary statistics
            logger.info(f"Processing completed in {datetime.now() - start_time}")
            logger.info(f"Statistics: {stats}")
            return output_df
        except Exception as e:
            logger.error(f"Error processing rows: {e}", exc_info=True)
            return pd.DataFrame()

        finally:
            self.save_urls_store()

    def process_image_urls(self, image_urls: str) -> str: 
        if image_urls:
            image_urls_list = image_urls.split()
            processed_urls = []
            for url in image_urls_list:
                try:
                    if url in self.urls_store:
                        processed_urls.extend(self.urls_store[url])
                        continue
                    final_url = get_final_dropbox_url(url, self.s)
                    processed_urls.append(final_url)
                    logger.debug(f"Processed image URL: {url} -> {final_url}")

                    if final_url:
                        self.urls_store.setdefault(url, [])
                        if final_url not in self.urls_store[url]:
                            self.urls_store[url].append(final_url)


                except Exception as url_error:
                    logger.warning(f"Failed to process image URL {url}: {url_error}")
        else:
            image_urls = ''
        
        image_urls = " ".join(processed_urls)
        return image_urls
   
    def process_row(self, row: pd.Series) -> dict:
        print('row', row)
        if not row['Title']:
            raise MissingColumnError(f"Row {row} failed to process, did not contain Title")
        if not row['Price']:
            raise MissingColumnError(f"Row {row} failed to process, did not contain Price")
        if not row['Hosted Image URLs']:
            raise MissingColumnError(f"Row {row} failed to process, did not contain Hosted Image URLs")

        return {
            'Title': row['Title'],
            'Handle': create_product_url(row['Title']),
            'Body (HTML)': row['Description'],
            'Variant Price': clean_price(row['Price']),
            'Image Src': self.process_image_urls(row['Hosted Image URLs']),
            'Image Position': 1,
            'Image Alt Text': row['Title'],
            'Type': row['Type'],
            'Variant SKU': row['Sequence No.'],
            'Dimensions (product.metafields.custom.dimensions)': create_measurements(row['Dimensions']),
        }


    def save_urls_store(self):
        with open(self.urls_store_url, 'w+') as f:
            json.dump(self.urls_store, f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Import Shopify spreadsheet')
    parser.add_argument(dest='excel_in', type=str, help='Input Excel file')
    parser.add_argument('--clear_urls_store', action='store_true', help='Clear the urls store')
    parser.add_argument('--temporary_prices', action='store_true', help='Use temporary prices')
    parser.add_argument('--force', action='store_true', help='Force import even if spreadsheet is not valid')
    args = parser.parse_args()
    csv_out = f'{args.excel_in.split(".")[0]}-shopify.csv'
    args = parser.parse_args()

    importer = ShopifyImporter(args.excel_in, csv_out, args.clear_urls_store, args.temporary_prices)
    if not importer.check_spreadsheet():
        logger.error("Spreadsheet is not valid")
        if not args.force:
            exit(1)
        else:
            logger.warning("Force import is enabled, continuing with import")
    importer.import_rows(args.excel_in, csv_out)
