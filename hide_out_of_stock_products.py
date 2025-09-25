import pandas as pd
import numpy as np

def hide_out_of_stock_products(input_file, output_file):
    try:
        # Read the product spreadsheet
        print(f"\nReading product file: {input_file}")
        products_df = pd.read_csv(input_file)
        print(f"Found {len(products_df)} products")
        
        # Track updates for reporting
        updated_products = []
        hidden_products = []
        
        # Process each product
        for index, product in products_df.iterrows():
            try:
                # Check if Stock column exists and is not null
                if 'Stock' in product and pd.notna(product['Stock']):
                    # Try to convert stock to number (handle cases where it might be string)
                    try:
                        stock = float(product['Stock'])
                        if stock == 0:
                            # Set visibility to No for zero stock
                            product['Visible'] = 'No'
                            hidden_products.append({
                                'Title': product.get('Title', 'Unknown'),
                                'Category': product.get('Categories', 'Unknown'),
                                'Stock': stock
                            })
                    except ValueError:
                        # If stock is "Unlimited" or other non-numeric value, keep as is
                        pass
                
                # Add the product to updated list (whether modified or not)
                updated_products.append(product)
                
            except Exception as e:
                print(f"Warning: Could not process product {product.get('Title', 'Unknown')}: {str(e)}")
                # Still add the product to maintain data integrity
                updated_products.append(product)
                continue
        
        # Create DataFrame with all products (modified and unmodified)
        if updated_products:
            print(f"\nSaving {len(updated_products)} products to {output_file}")
            updated_df = pd.DataFrame(updated_products)
            updated_df.to_csv(output_file, index=False)
            
            # Print summary
            print(f"\nUpdate Summary:")
            print(f"{'='*50}")
            print(f"Total products processed: {len(products_df)}")
            print(f"Products hidden (out of stock): {len(hidden_products)}")
            
            # Print details of hidden products
            if hidden_products:
                print("\nHidden Products (Out of Stock):")
                for product in hidden_products:
                    print(f"\nTitle: {product['Title']}")
                    print(f"Category: {product['Category']}")
                    print(f"Stock: {product['Stock']}")
            
            print(f"\nUpdated product list saved to: {output_file}")
        else:
            print("\nNo products were processed")
        
    except Exception as e:
        print(f"Error processing file {input_file}: {str(e)}")

if __name__ == "__main__":
    from datetime import datetime
    
    # Input file name
    input_file = 'products_Mar-04_12-42-35PM.csv'
    
    # Generate output filename with timestamp
    timestamp = datetime.now().strftime("%m-%d_%H-%M-%S")
    output_file = f'products_{timestamp}_hidden_outofstock.csv'
    
    # Run the update
    print("Hiding out-of-stock products...")
    hide_out_of_stock_products(input_file, output_file) 