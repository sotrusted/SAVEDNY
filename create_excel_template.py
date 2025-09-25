import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Read the CSV file
df = pd.read_csv('price_increase_template.csv')

# Create Excel writer object
writer = pd.ExcelWriter('price_increase_template.xlsx', engine='openpyxl')

# Write the dataframe to excel
df.to_excel(writer, index=False, sheet_name='Price Increases')

# Get the workbook and the worksheet
workbook = writer.book
worksheet = writer.sheets['Price Increases']

# Define styles
header_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
header_font = Font(color='FFFFFF', bold=True, size=12)
category_font = Font(bold=True)
border = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)

# Format headers
for cell in worksheet[1]:
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal='center', vertical='center')

# Format all cells
for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row, min_col=1, max_col=worksheet.max_column):
    for cell in row:
        cell.border = border
        cell.alignment = Alignment(vertical='center')
        # Bold the Category column
        if cell.column == 1 and cell.row > 1:
            cell.font = category_font

# Adjust column widths
for col in worksheet.columns:
    max_length = 0
    column = col[0].column_letter
    for cell in col:
        try:
            if len(str(cell.value)) > max_length:
                max_length = len(str(cell.value))
        except:
            pass
    adjusted_width = (max_length + 2)
    worksheet.column_dimensions[column].width = adjusted_width

# Freeze the header row
worksheet.freeze_panes = 'A2'

# Set row height for header
worksheet.row_dimensions[1].height = 25

# Auto-filter
worksheet.auto_filter.ref = worksheet.dimensions

# Save the file
writer.close()

print("Excel template has been created as 'price_increase_template.xlsx'") 