import pandas as pd
import numpy as np
from collections import defaultdict

def load_price_increases():
    try:
        # Read the price increases rubric
        print("Reading price increase rubric...")
        increases_df = pd.read_csv('kq price increases.csv', skiprows=1)
        print(f"Found {len(increases_df)} rows in price increase rubric")
        
        # Clean up the dataframe
        increases_df = increases_df.dropna(how='all')  # Drop completely empty rows
        
        # Create a dictionary of price updates where each key can have multiple rules
        price_updates = defaultdict(list)
        current_category = None
        current_url = None
        
        for _, row in increases_df.iterrows():
            # Update category and URL only if they are present
            if pd.notna(row['Product Category']) and pd.notna(row['Category URL']):
                current_category = row['Product Category']
                current_url = row['Category URL'].strip()
                print(f"\nProcessing category: {current_category} with URL: {current_url}")
            
            # Process price updates using current_url (which persists from previous rows)
            if current_url and pd.notna(row['Old Price']) and pd.notna(row['New Price']):
                try:
                    old_price = float(row['Old Price'])
                    new_price = float(row['New Price'])
                    subcategory = row['Subcategory'] if pd.notna(row['Subcategory']) else ''
                    # Store all rules for this category/price combination
                    price_updates[(current_url, old_price)].append({
                        'new_price': new_price,
                        'category': current_category,
                        'subcategory': subcategory
                    })
                    print(f"Added price update rule: ${old_price} → ${new_price}")
                except (ValueError, TypeError) as e:
                    print(f"Warning: Could not process prices for {current_category}: {str(e)}")
                    continue

        
        print(f"\nTotal price update rules created: {len(price_updates)}")
        return price_updates
    
    except Exception as e:
        print(f"Error loading price increases: {str(e)}")
        return {}

def get_user_choice(product, rules):
    print("\nFound conflicting rules for product:")
    print(f"Product Name: {product.get('Title', 'Unknown')}")
    print(f"Product URL: {product.get('Product URL', 'Unknown')}")
    print(f"Description: {product.get('Description', 'Unknown')}")
    print(f"Category: {product.get('Categories', 'Unknown')}")
    print(f"Tags: {product.get('Tags', 'Unknown')}")
    print(f"Current Price: ${product.get('Price', 'Unknown')}")
    print("\nAvailable price update rules:")
    
    for i, rule in enumerate(rules, 1):
        print(f"{i}. Category: {rule['category']}")
        if rule['subcategory']:
            print(f"   Subcategory: {rule['subcategory']}")
        print(f"   New Price: ${rule['new_price']}")
    
    print("\nOptions:")
    print("1-{}: Select corresponding rule".format(len(rules)))
    print("p: Pass (skip this product)")
    
    while True:
        choice = input("\nEnter your choice: ").lower()
        if choice == 'p':
            return None
        try:
            if choice == '':
                choice_num = 1
            else:
                choice_num = int(choice)

            if 1 <= choice_num <= len(rules):
                return rules[choice_num - 1]['new_price']
        except ValueError:
            pass
        print("Invalid choice. Please try again.")


def match_key(key, price_updates):
    # Check if the key is in the price_updates dictionary or if the category url is a subcategory of a category in the price_updates dictionary
    if key in price_updates:
        return True
    for key in price_updates:
        key_category = key[0]
        update_category = key[0]
        if key_category.startswith(update_category):
            return True
    return False

def is_collaboration(product):
    # Check if the product is a collaboration product
    if 'collaboration' in product.get('Description', '').lower():
        return True
    collaborations = ['lukas the illustrator','fee greening','dnr','utopia goods','voutsa','andrea zanatelli','wayne pate', 'domain of the flowerings', 
                      'best made', 'chez dede']
    for collaboration in collaborations:
        if collaboration.lower() in product.get('Title', '').lower() or collaboration.lower() in product.get('Product URL', '').lower() or collaboration.lower() in product.get('Description', '').lower():
            return True

    return False

def map_indexes_to_categories(products_df):
    """
    Create mappings for variant IDs to categories using a sequential processing approach.
    This handles cases where variant rows might have blank titles or different IDs.
    """
    # Initialize mappings
    id_to_category = {}
    variant_id_to_category = {}
    title_to_category = {}
    
    # Track the current product group
    current_title = None
    current_category = None
    
    # Process rows in their original order to maintain product grouping
    for index, product in products_df.iterrows():
        title = product.get('Title', '')
        product_id = product.get('Product ID [Non Editable]', '')
        variant_id = product.get('Variant ID [Non Editable]', '')
        category = product.get('Categories', '')
        
        # If we have a non-empty title, update our current title
        if not pd.isna(title) and title != '':
            current_title = title
        
        # If this row has a category, update our current category
        if not pd.isna(category) and category != '':
            current_category = category
            if current_title:
                title_to_category[current_title] = category
        
        # Map IDs using the current category if available
        if current_category:
            if not pd.isna(product_id) and product_id != '':
                id_to_category[product_id] = current_category
                print(f"Mapped Product ID {product_id} ({current_title or 'Unknown'}) to category: {current_category}")
            
            if not pd.isna(variant_id) and variant_id != '':
                variant_id_to_category[variant_id] = current_category
                print(f"Mapped Variant ID {variant_id} ({current_title or 'Unknown'}) to category: {current_category}")
    
    print(f"Created mapping for {len(id_to_category)} product IDs and {len(variant_id_to_category)} variant IDs")
    print(f"Created mapping for {len(title_to_category)} unique product titles")
    
    return id_to_category, variant_id_to_category, title_to_category


def update_product_prices(input_file, output_file, interactive=True, skip_file=None):
    try:
        # Load the price increase rubric
        price_updates = load_price_increases()
        if not price_updates:
            print("No price update rules found. Exiting.")
            return

        # Read the product spreadsheet
        print(f"\nReading product file: {input_file}")
        products_df = pd.read_csv(input_file)
        print(f"Found {len(products_df)} products")
        
        # Track updates for reporting
        updated_products = []
        skipped_products = []

        cache_df = pd.read_csv('updated_cache.csv')         

        # Create mappings for product IDs and variant IDs to categories
        id_to_category, variant_id_to_category, title_to_category = \
            map_indexes_to_categories(products_df)

        print(id_to_category)
        print(variant_id_to_category)


        while interactive:
            stop = input('Continue? (y/n)')
            stop = ''
            if stop == 'n':
                return
            elif stop == 'y' or not stop:
                interactive = False

        # Update prices based on matches
        for index, product in products_df.iterrows():
            try:
                product_id = product.get('Product ID [Non Editable]', '')
                variant_id = product.get('Variant ID [Non Editable]', '')
                
                # Get category - either directly from product or from our mappings
                category_url = product.get('Categories', '')
                
                if pd.isna(category_url) or category_url == '':
                    # Try to get category from product ID mapping
                    if product_id and product_id in id_to_category:
                        category_url = id_to_category[product_id]
                        print(f"Using product ID mapped category for {product.get('Title', 'Unknown')}: {category_url}")
                    # If that fails, try variant ID mapping
                    elif variant_id and variant_id in variant_id_to_category:
                        category_url = variant_id_to_category[variant_id]
                        print(f"Using variant ID mapped category for {product.get('Title', 'Unknown')}: {category_url}")
                    else:
                        print(f"No category found for product: {product.get('Title', 'Unknown')}")
                        continue

                category_url = category_url.strip()

                if pd.isna(product.get('Price')):
                    continue
                    
                current_price = float(product['Price'])
                
                # Try to find matching price update rules
                key = (category_url, current_price)

                key_match = match_key(key, price_updates)
                
                if key in price_updates:
                    rules = price_updates[key]
                    
                    if len(rules) == 1:
                        # If only one rule, apply it automatically
                        new_price = rules[0]['new_price']
                        product['Price'] = new_price
                        updated_products.append(product)
                        print(f"Updated price for {product.get('Title', 'Unknown')}: ${current_price} → ${new_price}")
                    else:
                        # If multiple rules, decide if it is a collaboration product 
                        is_collab = is_collaboration(product)
                        if is_collab:
                            # If it is a collaboration product, apply the rule with the highest price
                            new_prices = [rule['new_price'] for rule in rules]
                            new_price = max(new_prices)
                            product['Price'] = new_price
                            updated_products.append(product)
                            print(f"Updated price for {product.get('Title', 'Unknown')}: ${current_price} → ${new_price}")
                        # Then check if the product has already been decided in the cache csv 
                        elif product.get('Title', '') in cache_df['Title'].values:
                            new_price = cache_df[cache_df['Title'] == product.get('Title', '')]['Price'].values[0]
                        else:
                            # If it is not a collaboration product, ask for user input
                            new_price = get_user_choice(product, rules)
                            if new_price is not None:
                                product['Price'] = new_price
                                updated_products.append(product)
                                print(f"Updated price for {product.get('Title', 'Unknown')}: ${current_price} → ${new_price}")
                            else:
                                skipped_products.append({
                                    'Title': product.get('Title', 'Unknown'),
                                    'Category': category_url,
                                    'Current Price': current_price
                                })
                                print(f"Skipped product: {product.get('Title', 'Unknown')}")
            
            except Exception as e:
                print(f"Warning: Could not process product {product.get('Title', 'Unknown')}: {str(e)}")
                continue
        
        # Save only the updated products
        if updated_products:
            print(f"\nSaving {len(updated_products)} updated products to {output_file}")
            updated_df = pd.DataFrame(updated_products)
            updated_df.to_csv(output_file, index=False)
            
            # Print summary
            print(f"\nPrice Update Summary:")
            print(f"{'='*50}")
            print(f"Total products processed: {len(products_df)}")
            print(f"Products updated: {len(updated_products)}")
            print(f"Products skipped: {len(skipped_products)}")
            
            # Print details of updates
            print("\nUpdated Products:")
            for product in updated_products:
                print(f"\nTitle: {product.get('Title', 'Unknown')}")
                print(f"Category: {product.get('Categories', '')}")
                print(f"New Price: ${product.get('Price', 'Unknown')}")
            
            # Print skipped products
            if skipped_products:
                print("\nSkipped Products:")
                for product in skipped_products:
                    print(f"\nTitle: {product['Title']}")
                    print(f"Category: {product['Category']}")
                    print(f"Current Price: ${product['Current Price']}")
        else:
            print("\nNo products were updated")
        
    except Exception as e:
        print(f"Error processing file {input_file}: {str(e)}")

if __name__ == "__main__":
    inv_name = 'products_Mar-07_07-02-06PM.csv'
    
    from datetime import datetime
    output_file = f'products_{datetime.now().strftime("%m-%d_%H-%M-%S")}_updated.csv'
    update_product_prices(inv_name, output_file, interactive=False)