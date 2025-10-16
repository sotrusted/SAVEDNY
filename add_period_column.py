#!/usr/bin/env python3
"""
Script to add a "Period Made" column to chairish-furniture-rows-sqsp.csv
Extracts century information from Title and Description columns.
"""

import pandas as pd
import re
import sys
from pathlib import Path

def extract_period(text):
    """
    Extract period information from text.
    Looks for patterns like "18th Century", "19th Century", "20th Century"
    
    Args:
        text (str): Text to search for period information
        
    Returns:
        str: The century found, or empty string if none found
    """
    if pd.isna(text) or not isinstance(text, str):
        return ""
    
    # Define the centuries we're looking for with specific patterns
    # Use word boundaries to ensure exact matches
    century_patterns = [
        # 17th Century patterns
        (r'\b17th[\s\-]*centur[yi]\b|\b17th[\s\-]*c\.?\b', "17th Century"),
        # 18th Century patterns  
        (r'\b18th[\s\-]*centur[yi]\b|\b18th[\s\-]*c\.?\b', "18th Century"),
        # 19th Century patterns
        (r'\b19th[\s\-]*centur[yi]\b|\b19th[\s\-]*c\.?\b', "19th Century"), 
        (r'\blate[\s\-]*19th[\s\-]*centur[yi]\b', "19th Century"),
        (r'\bearly[\s\-]*19th[\s\-]*centur[yi]\b', "19th Century"),
        # 20th Century patterns
        (r'\b20th[\s\-]*centur[yi]\b|\b20th[\s\-]*c\.?\b', "20th Century"),
        (r'\bearly[\s\-]*20th[\s\-]*centur[yi]\b', "20th Century"),
        (r'\bearly[\s\-]*20h[\s\-]*centur[yi]\b', "20th Century"),  # Handle typo "20h"
        (r'\bmid[\s\-]*20th[\s\-]*centur[yi]\b', "20th Century"),
        # Date ranges that indicate centuries
        (r'\b16\d{2}[\s\-]*s?\b', "17th Century"),  # 1600s
        (r'\b17\d{2}[\s\-]*s?\b', "18th Century"),  # 1700s
        (r'\b18\d{2}[\s\-]*s?\b', "19th Century"),  # 1800s
        (r'\b19[0-4]\d[\s\-]*s?\b', "20th Century"),  # 1900-1949
        (r'\b19[5-9]\d[\s\-]*s?\b', "20th Century"),  # 1950-1999
        (r'\bcirca[\s\-]*19[0-4]\d\b', "20th Century"),  # circa 1900-1949
        (r'\bcirca[\s\-]*18\d{2}\b', "19th Century"),   # circa 1800s
        (r'\bcirca[\s\-]*17\d{2}\b', "18th Century"),   # circa 1700s
        # Specific decade patterns
        (r'\b1970[\s\-]*s?\b', "20th Century"),
        (r'\b1930[\s\-]*s?\b', "20th Century"),
        (r'\(\s*1930s?\s*\)', "20th Century"),  # (1930s)
        # Movement-based dating
        (r'\bjacobean\b', "17th Century"),  # Jacobean period is 17th century
        (r'\baesthetic[\s\-]*movement\b', "19th Century"),  # Aesthetic movement is 19th century
        (r'\bmid[\s\-]*century\b', "20th Century"),  # Mid-century modern
        # Handle typos
        (r'\b19th[\s\-]*centruy\b', "19th Century"),  # Common typo
        (r'\b18th[\s\-]*centuty\b', "18th Century"),  # Common typo
        (r'\b17th[\s\-]*centuty\b', "17th Century"),  # Common typo
        (r'\b17th[\s\-]*/[\s\-]*18th[\s\-]*centuty\b', "18th Century"),  # "17th / 18th centuty" - default to 18th
        # 21st Century
        (r'\b20[0-9]{2}\b', "21st Century"),  # 2000-2099
        (r'\b21st[\s\-]*centur[yi]\b', "21st Century")
    ]
    
    # Convert to lowercase for case-insensitive matching
    text_lower = text.lower()
    
    # Look for each century pattern
    for pattern, century in century_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return century
    
    return ""

def add_period_column(input_file, output_file=None):
    """
    Add Period Made column to the CSV file.
    
    Args:
        input_file (str): Path to input CSV file
        output_file (str): Path to output CSV file (optional)
    """
    try:
        # Read the CSV file
        print(f"Reading {input_file}...")
        df = pd.read_csv(input_file)
        
        print(f"Loaded {len(df)} rows")
        
        # Create the Period Made column by checking both Title and Description
        print("Extracting period information...")
        
        def get_period_for_row(row):
            # Check Title first
            title_period = extract_period(row.get('Title', ''))
            if title_period:
                return title_period
            
            # If not found in title, check Description
            description_period = extract_period(row.get('Description', ''))
            return description_period
        
        # Apply the function to each row
        df['Period Made'] = df.apply(get_period_for_row, axis=1)
        
        # Count how many periods were found
        period_counts = df['Period Made'].value_counts()
        print("\nPeriod extraction results:")
        for period, count in period_counts.items():
            if period:  # Don't show empty strings
                print(f"  {period}: {count} items")
        
        empty_count = (df['Period Made'] == '').sum()
        if empty_count > 0:
            print(f"  No period found: {empty_count} items")
        
        # Determine output file name
        if output_file is None:
            input_path = Path(input_file)
            output_file = input_path.parent / f"{input_path.stem}_with_period{input_path.suffix}"
        
        # Save the updated CSV
        print(f"\nSaving to {output_file}...")
        df.to_csv(output_file, index=False)
        
        print(f"Successfully added 'Period Made' column!")
        print(f"Output saved to: {output_file}")
        
        # Show a few examples
        print("\nSample results:")
        sample_df = df[df['Period Made'] != ''].head(5)
        for _, row in sample_df.iterrows():
            print(f"  Title: {row['Title'][:50]}...")
            print(f"  Period Made: {row['Period Made']}")
            print()
        
        return output_file
        
    except FileNotFoundError:
        print(f"Error: File {input_file} not found")
        return None
    except Exception as e:
        print(f"Error processing file: {e}")
        return None

def main():
    """Main function to run the script."""
    input_file = "/Users/basic/SAVEDNY/chairish-furniture-rows-sqsp.csv"
    
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    
    if not Path(input_file).exists():
        print(f"Error: Input file {input_file} does not exist")
        sys.exit(1)
    
    output_file = add_period_column(input_file)
    
    if output_file:
        print(f"\n✅ Success! Period information added to {output_file}")
    else:
        print("❌ Failed to process the file")
        sys.exit(1)

if __name__ == "__main__":
    main()
