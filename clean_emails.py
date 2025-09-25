import pandas as pd
import re

# List of disposable and high-bounce email domains
HIGH_BOUNCE_DOMAINS = {
    # Temporary/disposable email domains
    'tempmail.com', 'temp-mail.org', 'guerrillamail.com', '10minutemail.com', 'mailinator.com',
    'throwawaymail.com', 'yopmail.com', 'sharklasers.com', 'spam4.me', 'dispostable.com',
    
    # Free email domains with historically high bounce rates
    'mail.ru', 'inbox.ru', 'list.ru', 'bk.ru', 'rambler.ru',
    'aol.com', 'aim.com',
    
    # Misspelled common domains (often typos)
    'gmial.com', 'gmal.com', 'gamil.com', 'gnail.com', 'gmai.com',
    'hotmai.com', 'hotmal.com', 'hotmial.com', 'hotmil.com',
    'yahooo.com', 'yaho.com', 'yahooo.com', 'yaoo.com',
    
    # Role accounts (often bounce)
    'admin@', 'webmaster@', 'postmaster@', 'hostmaster@', 'marketing@',
    'sales@', 'support@', 'info@', 'contact@', 'noreply@'
}

def is_role_account(email):
    role_prefixes = ['admin', 'webmaster', 'postmaster', 'hostmaster', 'marketing',
                     'sales', 'support', 'info', 'contact', 'noreply', 'no-reply']
    local_part = email.split('@')[0]
    return any(local_part.startswith(prefix) for prefix in role_prefixes)

def is_high_bounce_risk(email):
    domain = email.split('@')[-1].lower()
    return (
        domain in HIGH_BOUNCE_DOMAINS or
        is_role_account(email) or
        len(email.split('@')[0]) < 3  # Very short local parts often bounce
    )

def clean_email(email):
    if pd.isna(email):
        return ''
    
    # Convert to lowercase
    email = str(email).lower().strip()
    
    # Remove any whitespace
    email = email.replace(' ', '')
    
    # Remove any special characters except @ and .
    email = re.sub(r'[^\w\s@.-]', '', email)
    
    # Basic validation
    if not re.match(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$', email):
        return ''
    
    # Check for high bounce risk
    if is_high_bounce_risk(email):
        print(f"Removing high bounce risk email: {email}")
        return ''
        
    return email

# Read the input file (can be CSV or Excel)
try:
    # Try reading as CSV first
    df = pd.read_csv('email_list.csv')
except:
    try:
        # If CSV fails, try Excel
        df = pd.read_excel('email_list.xlsx')
    except:
        print("Please ensure your file is named 'email_list.csv' or 'email_list.xlsx'")
        exit()

# Identify the email column
email_columns = [col for col in df.columns if 'email' in col.lower()]
if not email_columns:
    print("No column with 'email' in its name found. Please rename your email column.")
    exit()

email_column = email_columns[0]

# Clean the emails
print("\nCleaning emails and checking for bounce risks...")
df['Cleaned_Email'] = df[email_column].apply(clean_email)

# Remove rows with empty emails
df_clean = df[df['Cleaned_Email'] != ''].copy()

# Save the results
output_file = 'cleaned_emails.csv'
df_clean.to_csv(output_file, index=False)

# Print statistics
total_emails = len(df)
valid_emails = len(df_clean)
removed_emails = total_emails - valid_emails

print(f"\nEmail Cleaning Results:")
print(f"Total emails processed: {total_emails}")
print(f"Valid emails: {valid_emails}")
print(f"Removed emails: {removed_emails}")
print(f"\nCleaned emails saved to: {output_file}")

# Domain statistics
print("\nDomain Statistics:")
domain_stats = df_clean['Cleaned_Email'].apply(lambda x: x.split('@')[1]).value_counts()
print(domain_stats.head(10))

# Show sample of cleaned emails
print("\nSample of cleaned emails:")
print(df_clean['Cleaned_Email'].head()) 