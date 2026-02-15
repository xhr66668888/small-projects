import pandas as pd
import os

# File paths
input_file = 'Existing Database/WHO ATC-DDD 2024-07-31.csv'
output_file = 'atc_hierarchy.csv'

def generate_hierarchy():
    print(f"Loading data from {input_file}...")
    try:
        df = pd.read_csv(input_file)
    except FileNotFoundError:
        print(f"Error: File {input_file} not found.")
        return

    # Create a lookup dictionary: Code -> Name
    # Ensure codes are strings and strip whitespace
    df['atc_code'] = df['atc_code'].astype(str).str.strip()
    df['atc_name'] = df['atc_name'].astype(str).str.strip()
    
    atc_map = pd.Series(df.atc_name.values, index=df.atc_code).to_dict()
    
    print("Dictionary created. Processing Level 5 codes...")

    # Filter for Level 5 codes (length 7)
    # Some codes might be longer or shorter, strictly L5 is 7 chars
    l5_df = df[df['atc_code'].str.len() == 7].copy()
    
    if l5_df.empty:
        print("No Level 5 codes found.")
        return

    # Helper function to get name safely
    def get_name(code):
        return atc_map.get(code, "Unknown")

    # Create hierarchy columns
    # L5 is the row itself
    l5_df['ATC_Code'] = l5_df['atc_code']
    l5_df['ATC_Name'] = l5_df['atc_name']
    
    # L4: First 5 chars
    l5_df['ATC_L4_Code'] = l5_df['ATC_Code'].str[:5]
    l5_df['ATC_L4_Name'] = l5_df['ATC_L4_Code'].apply(get_name)
    
    # L3: First 4 chars
    l5_df['ATC_L3_Code'] = l5_df['ATC_Code'].str[:4]
    l5_df['ATC_L3_Name'] = l5_df['ATC_L3_Code'].apply(get_name)
    
    # L2: First 3 chars
    l5_df['ATC_L2_Code'] = l5_df['ATC_Code'].str[:3]
    l5_df['ATC_L2_Name'] = l5_df['ATC_L2_Code'].apply(get_name)
    
    # L1: First 1 char
    l5_df['ATC_L1_Code'] = l5_df['ATC_Code'].str[:1]
    l5_df['ATC_L1_Name'] = l5_df['ATC_L1_Code'].apply(get_name)

    # Select and reorder columns
    output_columns = [
        'ATC_Code', 'ATC_Name',
        'ATC_L4_Code', 'ATC_L4_Name',
        'ATC_L3_Code', 'ATC_L3_Name',
        'ATC_L2_Code', 'ATC_L2_Name',
        'ATC_L1_Code', 'ATC_L1_Name'
    ]
    
    final_df = l5_df[output_columns]
    
    print(f"Processed {len(final_df)} records.")
    
    # Save to CSV
    final_df.to_csv(output_file, index=False)
    print(f"Successfully saved hierarchy to {output_file}")

if __name__ == "__main__":
    generate_hierarchy()
