from flask import Flask, render_template, request
import pandas as pd
import re

app = Flask(__name__)

# Load the product data
def load_products():
    try:
        # Try to load the art inventory
        df_art = pd.read_csv('new_art_inventory.csv')
        df_art['category'] = 'art'
    except:
        df_art = pd.DataFrame()
    
    try:
        # Try to load the malletiers inventory
        df_malletiers = pd.read_csv('new_allinfo_inventory.csv')
        df_malletiers['category'] = 'bags'
    except:
        df_malletiers = pd.DataFrame()
    
    # Combine the dataframes
    df = pd.concat([df_art, df_malletiers], ignore_index=True)
    return df

# Search function
def search_products(query, category=None, min_price=None, max_price=None):
    df = load_products()
    
    if not query and not category and not min_price and not max_price:
        return df
    
    # Convert prices to numeric
    df['Price'] = pd.to_numeric(df['Price'], errors='coerce')
    
    # Initialize mask
    mask = pd.Series(True, index=df.index)
    
    if query:
        # Search in title and description
        query = query.lower()
        title_mask = df['Title'].str.lower().str.contains(query, na=False)
        desc_mask = df['Description'].str.lower().str.contains(query, na=False)
        mask = mask & (title_mask | desc_mask)
    
    if category:
        mask = mask & (df['category'] == category)
    
    if min_price is not None:
        mask = mask & (df['Price'] >= float(min_price))
    
    if max_price is not None:
        mask = mask & (df['Price'] <= float(max_price))
    
    return df[mask]

@app.route('/')
def index():
    return render_template('search.html')

@app.route('/search')
def search():
    query = request.args.get('q', '')
    category = request.args.get('category')
    min_price = request.args.get('min_price')
    max_price = request.args.get('max_price')
    
    results = search_products(query, category, min_price, max_price)
    
    if request.headers.get('HX-Request'):
        return render_template('_results.html', results=results)
    return render_template('search.html', results=results)

if __name__ == '__main__':
    app.run(debug=True) 