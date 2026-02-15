import csv

def load_cms_descriptions(filepath):
    """
    Parses CMS32_DESC_LONG_SG.txt.
    Format assumption: Space separated. First token is Code, rest is Description.
    Returns dict: {Code (str): Description (str)}
    """
    desc_map = {}
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            
            # Split by first whitespace
            parts = stripped.split(maxsplit=1)
            if len(parts) == 2:
                code = parts[0].strip()
                text = parts[1].strip()
                
                # Logic: "Treat the code as a String. Ensure you strip whitespace."
                # Check padding logic: "If the dictionary codes lack leading zeros... pad"
                # Input '0001' -> already padded.
                # Input '101' -> likely needs padding?
                # Let's simple check length. Standard ICD9 procedure is often 3-4 chars.
                # 00.01 is 4 digits.
                # If we see '1', pad to '001'? 
                # Code '0001' suggests 4 digits.
                # Code '0025' suggests 4 digits.
                # Let's trust the file codes but maybe ensure string consistency.
                
                desc_map[code] = text
                
                # Fallback: if code is '0001', also map '1'? No, hierarchy uses padded '01', '001'.
                # Actually, our hierarchy uses '0101' (4 digit) or '038' (3 digit).
                # If CMS file has '0001', it matches '0001'.
                # If CMS file has '38', it matches '038' if we pad.
                # Let's add a padded version key just in case.
                
                if code.isdigit() and len(code) < 3:
                     padded = code.zfill(3)
                     if padded not in desc_map:
                         desc_map[padded] = text
                
    return desc_map

def main():
    cms_file = 'CMS32_DESC_LONG_SG.txt'
    input_csv = 'icd9_procedure_hierarchy_complete.csv'
    output_csv = 'icd9_procedure_hierarchy_final.csv'
    
    print(f"Loading descriptions from {cms_file}...")
    descriptions = load_cms_descriptions(cms_file)
    print(f"Loaded {len(descriptions)} descriptions.")
    
    # Debug sample
    debug_keys = list(descriptions.keys())[:5]
    print(f"Sample Dictionary Keys: {debug_keys}")
    
    print(f"Reading {input_csv}...")
    rows = []
    with open(input_csv, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            rows.append(row)
            
    # Update descriptions
    updated_count = 0
    match_fail_sample = []
    
    for row in rows:
        code = row['Procedure_Code']
        desc = descriptions.get(code)
        
        if desc:
            row['Procedure_Description'] = desc
            updated_count += 1
        else:
            # Fallback check?
            # Maybe row code '0101' vs dict code '101'?
            # If row code is padded, check unpadded?
            # '0101'.lstrip('0') -> '101'
            unpadded = code.lstrip('0')
            if unpadded in descriptions:
                row['Procedure_Description'] = descriptions[unpadded]
                updated_count += 1
            else:
                 if len(match_fail_sample) < 5:
                     match_fail_sample.append(code)
    
    print(f"Updated {updated_count} rows with descriptions.")
    if match_fail_sample:
        print(f"Sample Codes NOT found in dictionary: {match_fail_sample}")
    
    # Save
    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Saved to {output_csv}")

if __name__ == "__main__":
    main()
