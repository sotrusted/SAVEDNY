
"""
convert_squarespace_to_shopify.py
---------------------------------
Stand‑alone script to transform a Squarespace product export into a Shopify‑compatible
CSV (including variants & images).

USAGE
-----
1. Define ``import_csv`` (path to Squarespace export CSV).
2. Optionally define ``template_csv`` (Shopify product CSV template with correct columns).
   If omitted, a default minimal column list will be used.
3. Run the script: ``python convert_squarespace_to_shopify.py``.
   A new file ``<stem>_shopify.csv`` will be created in the same folder.

FEATURES
--------
• Handles unlimited variants (up to 3 option columns) per product.
• Splits multiple image URLs into image‑only rows (`Handle`, `Image Src`, `Image Position`,
  `Image Alt Text`).
• Populates required Shopify fields; optional columns are included but left blank.
• Forward‑fills product‑level data so each variant row inherits Title, Description, etc.
• Basic progress logging to console so you can track large conversions.

Author: ChatGPT
"""

import pandas as pd
import logging
import sys
from pathlib import Path
import re
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--import_csv", type=str, required=True)
parser.add_argument("--template_csv", type=str, required=False)
args = parser.parse_args()

import_csv = args.import_csv
template_csv = args.template_csv
# ----------------------------- CONFIGURATION ----------------------------- #
# Edit these at the top of the file or pass via environment vars / argparse
import_csv = import_csv
template_csv = template_csv or "product_template_csv.csv"       # (optional) Shopify template
# ------------------------------------------------------------------------ #

# ------------------------------ LOGGING SETUP --------------------------- #
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
# ------------------------------------------------------------------------ #

def extract_type_from_category(category: str) -> str:
    """Return the last slug component of a Squarespace category path."""
    if pd.isna(category) or not category:
        return ""
    last = category.strip("/").split("/")[-1]
    return re.sub(r"-+", " ", last).title()

def extract_breadcrumb_from_category(category: str) -> str:
    if pd.isna(category) or not category:
        return ""
    breadcrumb = re.sub(r'^/+|/+$', '', category)  # Remove leading/trailing slashes
    breadcrumb = re.sub(r'/+', ' > ', breadcrumb)  # Replace multiple slashes with " > "
    breadcrumb = breadcrumb.title()  # Capitalize first letter of each word
    print(breadcrumb)
    return breadcrumb

def build_shopify_rows(product_df: pd.DataFrame, template_cols: list[str]) -> list[dict]:
    """Convert a product group DataFrame (all variants) into Shopify rows."""
    rows = []

    # First (master) row carries product‑level fields
    master = product_df.iloc[0]

    title = master["Title"]
    description = master["Description"]
    handle = master["Product URL"]
    tags = master.get("Tags", "")
    category = master.get("Categories", "")
    price_col = next(c for c in product_df.columns if "price" in c.lower() and "compare" not in c.lower())

    # --------------------- Variant rows --------------------- #
    for _, var in product_df.iterrows():
        base = {k: "" for k in template_cols}  # start blank

        base.update(
            {
                "Handle": handle,
                "Title": title,
                "Body (HTML)": description,
                "Vendor": "Imported",
                "Product Category": extract_breadcrumb_from_category(category),
                "Type": extract_type_from_category(category),
                "Tags": tags,
                "Published": True if master.get("Visible", "Yes") == "Yes" else False,
                "Option1 Name": var.get("Option Name 1", ""),
                "Option1 Value": var.get("Option Value 1", ""),
                "Option2 Name": var.get("Option Name 2", ""),
                "Option2 Value": var.get("Option Value 2", ""),
                "Option3 Name": var.get("Option Name 3", ""),
                "Option3 Value": var.get("Option Value 3", ""),
                "Variant SKU": var.get("SKU", ""),
                "Variant Inventory Qty": var.get("Stock", ""),
                "Variant Inventory Policy": "deny",
                "Variant Fulfillment Service": "manual",
                "Variant Price": var.get(price_col, ""),
                "Variant Requires Shipping": "TRUE",
                "Status": "active",
            }
        )
        rows.append(base)

    # --------------------- Image rows ----------------------- #
    image_urls_field = master.get("Hosted Image URLs", "")
    if pd.notna(image_urls_field):
        image_urls = re.split(r"[\s,]+", str(image_urls_field).strip())
        for pos, url in enumerate(filter(None, image_urls), start=1):
            img_row = {k: "" for k in template_cols}
            img_row.update(
                {
                    "Handle": handle,
                    "Image Src": url,
                    "Image Position": pos,
                    "Image Alt Text": title,
                }
            )
            rows.append(img_row)

    return rows

def main() -> None:
    src = Path(import_csv)
    if not src.exists():
        logging.error("Input file %s not found.", src)
        sys.exit(1)

    logging.info("Loading Squarespace data: %s", src.name)
    sq = pd.read_csv(src)

    # Forward‑fill product‑level columns so every variant row inherits them
    product_cols = ["Title", "Description", "Product URL", "Categories", "Tags", "Visible"]
    
    # Create a copy to avoid modifying the original DataFrame
    sq_filled = sq.copy()
    
    # Group by Product URL and forward-fill within each group
    for product_url, group in sq.groupby("Product URL", sort=False):
        # Get indices for this product group
        indices = group.index
        # Forward-fill the product columns within this group only
        sq_filled.loc[indices, product_cols] = group[product_cols].ffill()
    
    sq = sq_filled

    # Determine Shopify column order
    if Path(template_csv).exists():
        template_cols = list(pd.read_csv(template_csv, nrows=0).columns)
        logging.info("Using column order from template: %s", template_csv)
    else:
        # Minimal required list
        template_cols = [
            "Handle",
            "Title",
            "Body (HTML)",
            "Vendor",
            "Product Category",
            "Type",
            "Tags",
            "Published",
            "Option1 Name",
            "Option1 Value",
            "Variant SKU",
            "Variant Inventory Qty",
            "Variant Inventory Policy",
            "Variant Fulfillment Service",
            "Variant Price",
            "Variant Requires Shipping",
            "Image Src",
            "Image Position",
            "Image Alt Text",
            "Status",
        ]
        logging.warning("Template CSV not found; using minimal column set.")

    # Group by handle (Product URL) after forward‑fill
    products = sq.groupby("Product URL", sort=False)

    all_rows = []
    for handle, group in products:
        logging.info("Processing product: %s (%d variants)", handle, len(group))
        all_rows.extend(build_shopify_rows(group.reset_index(drop=True), template_cols))

    # Create final DataFrame
    df_out = pd.DataFrame(all_rows, columns=template_cols)

    # Output path
    out_path = src.with_stem(src.stem + "_shopify")
    df_out.to_csv(out_path, index=False)
    logging.info("Saved Shopify file: %s", out_path.name)
    logging.info("Conversion complete: %d products, %d total rows.", products.ngroups, len(df_out))



if __name__ == "__main__":
    main()
