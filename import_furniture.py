import pandas as pd
import numpy as np
import re
import requests
import regex as re
import logging
from tqdm import tqdm
from datetime import datetime

from convert_art_to_csv import create_product_url, get_final_dropbox_url, default_values

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('furniture_import.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

default_stub = '/home/furniture'

default_values['Categories'] = default_stub
default_values['Tags'] = 'furniture'

template_df = pd.read_csv('cibelle.csv')
template_columns = template_df.columns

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
    return dimensions

def create_categories(subgroups: str, default_stub : str) -> list[str]:
    logger.debug(f"Processing categories: '{subgroups}'")
    if pd.isna(subgroups):
        logger.debug("Subgroups is NaN, returning empty list")
        return []
    
    subgroup_names = subgroups.split("/")
    categories = []
    logger.debug(f"Split into {len(subgroup_names)} subgroups: {subgroup_names}")
    
    for subgroup_name in subgroup_names:
        subgroup_name = subgroup_name.strip()
        url_safe_name = create_product_url(subgroup_name)
        category = default_stub + '/' + url_safe_name
        categories.append(category)
        logger.debug(f"Created category: {category}")
    
    result = " ".join(categories)
    logger.debug(f"Final categories string: '{result}'")
    return result

def import_rows(df: pd.DataFrame, output_file: str) -> pd.DataFrame:
    return df

def import_rows(csv_in: str, csv_out: str) -> pd.DataFrame:
    start_time = datetime.now()
    logger.info(f"Starting furniture import from {csv_in} to {csv_out}")
    
    try:
        df = pd.read_csv(csv_in)

        logger.info(f"{df.head()}")
        num_rows = len(df)
        logger.info(f"Loaded {num_rows} rows from input CSV")
        
        # Initialize statistics
        stats = {
            'total_rows': num_rows,
            'processed_successfully': 0,
            'failed_rows': 0,
            'empty_titles': 0,
            'missing_columns': []
        }
        
        output_df = pd.DataFrame([default_values for _ in range(num_rows)])
        output_df = output_df.reindex(columns=template_columns)
        
        logger.info("Starting row processing with progress tracking...")
        
        # Process rows with progress bar
        for idx, row in tqdm(df.iterrows(), total=num_rows, desc="Processing furniture items"):
            try:
                logger.debug(f"Processing row {idx}: {row.get('Title', 'No Title')}")
                
                # Check for required columns
                required_columns = ['Title', 'Description', 'Categories', 'Dimensions', 'Hosted Image URLs']
                missing_cols = [col for col in required_columns if col not in row.index or pd.isna(row[col])]
                if missing_cols:
                    stats['missing_columns'].extend(missing_cols)
                    logger.warning(f"Row {idx} missing columns: {missing_cols}")
                
                # Process title
                title = row['Title'].strip() if not pd.isna(row['Title']) else ""
                if not title:
                    stats['empty_titles'] += 1
                    logger.warning(f"Row {idx} has empty title, skipping")
                    continue
                
                output_df.at[idx, 'Product URL'] = create_product_url(title)
                output_df.at[idx, 'Title'] = title
                
                # Process description
                description = row['Description'].strip() if not pd.isna(row['Description']) else ""
                output_df.at[idx, 'Description'] = description
                
                # Process categories
                categories = row['Categories'].strip() if not pd.isna(row['Categories']) else ""
                output_df.at[idx, 'Categories'] = create_categories(categories, default_stub)
                
                # Process measurements
                dimensions = row['Dimensions'].strip() if not pd.isna(row['Dimensions']) else ""
                measurements = create_measurements(dimensions)
                output_df.at[idx, 'Length'] = measurements['length']
                output_df.at[idx, 'Width'] = measurements['width']
                output_df.at[idx, 'Height'] = measurements['height']
                output_df.at[idx, 'Price'] = re.sub(r'[^\d.]', '', row['Price'].strip())
                
                # Process image URLs
                image_urls = row['Hosted Image URLs'].strip() if not pd.isna(row['Hosted Image URLs']) else ""
                if image_urls:
                    image_urls_list = image_urls.split()
                    logger.debug(f"Processing {len(image_urls_list)} image URLs for row {idx}")
                    processed_urls = []
                    for url in image_urls_list:
                        try:
                            final_url = get_final_dropbox_url(url)
                            processed_urls.append(final_url)
                            logger.debug(f"Processed image URL: {url} -> {final_url}")
                        except Exception as url_error:
                            logger.warning(f"Failed to process image URL {url}: {url_error}")
                            processed_urls.append(url)  # Keep original if processing fails
                    image_urls = " ".join(processed_urls)
                output_df.at[idx, 'Hosted Image URLs'] = image_urls
                
                stats['processed_successfully'] += 1
                logger.debug(f"Successfully processed row {idx}")
                
            except Exception as e:
                stats['failed_rows'] += 1
                logger.error(f"Error processing row {idx}: {e}", exc_info=True)
                continue
        
        # Fill missing columns
        logger.info("Filling missing columns...")
        for col in template_columns:
            if col not in output_df.columns:
                output_df[col] = ''
                logger.debug(f"Added missing column: {col}")
        
        output_df = output_df.reindex(columns=template_columns)
        
        # Filter out rows with empty titles
        initial_count = len(output_df)
        output_df = output_df[output_df['Title'] != ''].reset_index(drop=True)
        final_count = len(output_df)
        filtered_count = initial_count - final_count
        
        logger.info(f"Filtered out {filtered_count} rows with empty titles")
        
        # Save output
        output_df.to_csv(csv_out, index=False)
        
        # Calculate processing time
        end_time = datetime.now()
        processing_time = end_time - start_time
        
        # Log final statistics
        logger.info("=" * 50)
        logger.info("FURNITURE IMPORT COMPLETED")
        logger.info("=" * 50)
        logger.info(f"Processing time: {processing_time}")
        logger.info(f"Total rows in input: {stats['total_rows']}")
        logger.info(f"Successfully processed: {stats['processed_successfully']}")
        logger.info(f"Failed rows: {stats['failed_rows']}")
        logger.info(f"Empty titles: {stats['empty_titles']}")
        logger.info(f"Final output rows: {final_count}")
        logger.info(f"Success rate: {(stats['processed_successfully'] / stats['total_rows'] * 100):.1f}%")
        
        if stats['missing_columns']:
            unique_missing = list(set(stats['missing_columns']))
            logger.warning(f"Missing columns encountered: {unique_missing}")
        
        logger.info(f"Output saved to: {csv_out}")
        logger.info("=" * 50)
        
        return output_df
        
    except Exception as e:
        logger.error(f"Fatal error during import: {e}", exc_info=True)
        raise

def update_prices(csv_in: str, csv_out: str) -> pd.DataFrame:
    input_df = pd.read_csv(csv_in)
    output_df = pd.read_csv(csv_out)
    for idx, row in input_df.iterrows():
        price = row['Price']
        print(price)
        if pd.isna(price) or price == 'nan':
            continue
        output_df.at[idx, 'Price'] = re.sub(r'[^\d.]', '', row['Price'])
    output_df.to_csv(csv_out, index=False)
    return output_df
