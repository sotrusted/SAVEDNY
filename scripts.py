import pandas as pd
import re
import os
import shutil
import math

csv_file = 'newly shot item descriptions - January(1).csv'
links_file = 'jan-imagelinks'
csv_out = 'Jan-links-added1.csv'


def get_image_url(image_name, links_map):
    if not image_name:
        return ""
    print(f"Processing image: {image_name}")

    image_name = image_name.replace('_', '-')
    url = links_map.get(image_name, "")

    if url == "":
        if image_name.split('.')[-1] == 'JPEG':
            image = image_name.split('.')[0] + '.jpg'
            url = links_map.get(image, "")
        elif image_name.split('.')[-1] == 'jpg':
            image= image_name.split('.')[0] + '.JPEG'
            url = links_map.get(image, "")

    if url == "": 
        print(f"No match found for {image_name}")
    else:
        print(f"URL found: {url}")

    return url


def add_links(csv_file, links_file, csv_out):
    # Step 1: Read the CSV file into a DataFrame
    df = pd.read_csv(csv_file)
    print("DataFrame loaded successfully.")
    print(df.head())

    # Step 2: Create a dictionary mapping image names to their URLs
    with open(links_file) as f:
        image_links = f.read().splitlines()
        print("Image links loaded successfully.")
        print(image_links)

    image_links = [link for link in image_links if link \
                    and link[0] != '.' and '.' in link]

    links_map = { link.split('/')[-1]: link for link in image_links }
    print("Links map created successfully.")
    print(links_map)

    # Step 3: Update the DataFrame
    # Print the first few image names to debug

    print("Image names from DataFrame:")
    print(df['Image'].head())

    df['Image'] = df['Image'].apply(lambda x: '' if isinstance(x, float) and math.isnan(x) else x)
    # Apply the function and print the results
    print(df['Hosted Image URLs'].head())
    urls = df['Image'].apply(lambda x: get_image_url(x, links_map))
    df['Hosted Image URLs'] = df['Image'].apply(lambda x: get_image_url(x, links_map))
    print("Updated DataFrame with Hosted Image URLs:")
    print(df[['Image', 'Hosted Image URLs']].head())

    # Save the updated DataFrame back to a CSV file
    df.to_csv(csv_out, index=False)
    print("Updated DataFrame saved to 'Jan-links-added.csv'.")

    print("Hosted Image URLs:" + str(urls))

def get_unlinked_images(df):

    # Step 2: Filter the DataFrame to include only rows where 'Hosted Image URLs' is not null
    filtered_df = df[df['Hosted Image URLs'].notnull()]
    print("Filtered DataFrame:" + str(filtered_df)) 

    # Step 3: Extract the 'Image' column values from the filtered DataFrame
    image_array = filtered_df['Image'].tolist()
    print("Image array:" + str(image_array))    

    return image_array

def gather_images(image_list, root, dst):
   for r,d,f in os.walk(root):
       print("Root: " + r)
       for file in f:
            print("File: " + file)
            if file in image_list:
                print("Copying file: " + file)
                shutil.copy(os.path.join(r, file), dst)

def make_sqsp_csv(csv_in, csv_out):
    # Step 1: Read the original CSV file into a DataFrame
    og_df = pd.read_csv(csv_in)

   # Step 2: Define the desired columns 
    sqsp_columns = [
        'Product ID [Non Editable]', 'Variant ID [Non Editable]', 'Product Type [Non Editable]', 'Product Page', 
        'Product URL', 'Title', 'Description', 'SKU', 'Option Name 1', 'Option Value 1', 'Option Name 2', 
        'Option Value 2', 'Option Name 3', 'Option Value 3', 'Option Name 4', 'Option Value 4', 'Option Name 5', 
        'Option Value 5', 'Option Name 6', 'Option Value 6', 'Price', 'Sale Price', 'On Sale', 'Stock', 
        'Categories', 'Tags', 'Weight', 'Length', 'Width', 'Height', 'Visible', 'Hosted Image URLs'
    ]

    # Step 3: Create a new DataFrame with the desired columns
    new_df = pd.DataFrame(columns=sqsp_columns)

    # Step 4: Copy the relevant columns from the original DataFrame to the new DataFrame
    columns_to_copy = [
        'Title', 'Description', 'SKU', 'Option Name 1', 'Option Value 1', 'Option Name 2', 'Option Value 2', 
        'Option Name 3', 'Option Value 3', 'Option Name 4', 'Option Value 4', 'Option Name 5', 
        'Option Value 5', 'Option Name 6', 'Option Value 6', 'Price', 'Sale Price', 'On Sale', 
        'Stock', 'Categories', 'Tags', 'Weight', 'Length', 'Width', 'Height', 'Visible', 'Hosted Image URLs'
    ]

    for column in columns_to_copy:
        new_df[column] = og_df[column]

    def generate_product_url(title):
        # Remove special characters
        if not isinstance(title, str):
            title = str(title)
        title = re.sub(r'[^a-zA-Z0-9\s]', '', title)
        # Replace spaces with hyphens
        return title.replace(' ', '-')
    
    new_df['Product URL'] = new_df['Title'].apply(generate_product_url)

    new_df['Product Page'] = 'shop'

    # Step 5: Save the new DataFrame to a CSV file
    new_df.to_csv(csv_out, index=False)

def filter_emails(input_csv_path, clean_email_list_path, output_csv_path):
    # Step 1: Read the input CSV file into a DataFrame
    df = pd.read_csv(input_csv_path, header=None)
    print(df)
    
    # Step 2: Read the clean email list into a list
    with open(clean_email_list_path, 'r') as file:
        clean_emails = file.read().splitlines()
    
    # Step 3: Filter the DataFrame to include only rows where the email column is in the clean email list
    filtered_df = df[df[0].isin(clean_emails)]
    
    # Step 4: Export the filtered DataFrame to a new CSV file
    filtered_df.to_csv(output_csv_path, index=False)
    print(f"Filtered data saved to '{output_csv_path}'.")

def update_inventory_csv(inventory_csv_path, new_product_csv_path, output_csv_path):
    # Step 1: Read both CSV files into DataFrames
    inventory_df = pd.read_csv(inventory_csv_path)
    new_product_df = pd.read_csv(new_product_csv_path)
    
    # Step 2: Identify rows in the new product CSV that are already in the inventory CSV
    # and have their 'Visible' column set to 'No' in the inventory CSV
    merged_df = pd.merge(new_product_df, inventory_df, on='Product URL', suffixes=('_new', '_inventory'))
    merged_df.to_csv('merged.csv', index=False)
    rows_to_update = merged_df[merged_df['Visible_inventory'] == 'No']
    print(rows_to_update)
    
    # Step 3: Modify the 'Product URL' column of these rows in the inventory CSV
    def append_defunct(url):
        if url in rows_to_update['Product URL'].values:
            print(f"Marking URL '{url}' as defunct.")
            return f"{url}-defunct"
        else:
            return url
    
    inventory_df['Product URL'] = inventory_df['Product URL'].apply(append_defunct)
    
    # Step 4: Export the modified inventory CSV to the specified output path
    inventory_df.to_csv(output_csv_path, index=False)
    print(f"Updated inventory CSV saved to '{output_csv_path}'.")

if __name__ == '__main__':

    '''
    list_file = 'unlinked_images.txt'
    df = pd.read_csv(csv_out)
    print("DataFrame: " + str(df))
    image_array = get_unlinked_images(df)
    with open(list_file, 'w') as f:
        for image in image_array:
            f.write(image + '\n')

    root = 'postimages'
    with open(list_file) as f:
        image_list = f.read().splitlines()
    print('Image list: ' + str(image_list))

    dst = 'postimages-rest' 
    gather_images(image_list, root, dst)    

    '''

    '''

    add_links(csv_file, links_file, csv_out)
    '''
    '''
    make_sqsp_csv(csv_out, 'Jan_sqsp_import.csv')
    '''
    filter_emails('Subscribers.csv', 'clean_emails', 'clean_subscribers.csv')

    # update_inventory_csv('NEWSITE-products_Oct-16.csv', 'Jan_sqsp_real.csv', '1016_updated_inventory.csv')