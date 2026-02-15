import csv
import urllib.request
import io
import ssl

def load_l3_labels(filepath):
    """
    Loads L3 Labels from CCS_Services_Procedures_Labels.txt.
    Expected format: "ID,Label" (implied by user prompt) or "ID Label"?
    User said: "1, Incision and excision of CNS" -> clearly comma separated.
    Returns dict: {CCS_Code (str): Label (str)}
    """
    labels = {}
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                # Split by first comma
                parts = line.split(',', 1)
                if len(parts) == 2:
                    code = parts[0].strip()
                    label = parts[1].strip()
                    labels[code] = label
    except FileNotFoundError:
        print(f"Warning: {filepath} not found. Skipping L3 Label update.")
    return labels

def fetch_descriptions(url):
    """
    Fetches ICD-9 procedure descriptions from URL.
    Returns dict: {Procedure_Code (str): Description (str)}
    """
    descriptions = {}
    context = ssl._create_unverified_context()
    
    try:
        print(f"Downloading descriptions from {url}...")
        with urllib.request.urlopen(url, context=context) as response:
            content = response.read().decode('utf-8')
            
        csv_reader = csv.DictReader(io.StringIO(content))
        # Inspect columns: The URL is specifically "codes-icd-9-procedure.csv"
        # Usually has columns like "Code", "Description" or similar.
        # Let's handle variations or inspect the first row via Reader keys if needed.
        # But we can assume standard names or try to find them.
        # Common keys in CMS files: 'Code', 'Short Description', 'Long Description'.
        # Let's try to detect header.
        
        fieldnames = csv_reader.fieldnames
        code_col = None
        desc_col = None
        
        # Heuristic to find columns
        if fieldnames:
            for col in fieldnames:
                # Handle "ICD-9-CM" or "Code"
                # Prioritize ICD-9
                if 'icd-9' in col.lower():
                     code_col = col
                elif 'code' in col.lower() and 'desc' not in col.lower() and 'category' not in col.lower():
                     if not code_col: # Don't overwrite if better match found
                        code_col = col
                
                # Handle "Procedure Description" or "Description"
                if 'description' in col.lower() and 'short' not in col.lower():
                    desc_col = col
            
            # Fallback for desc if only short?
            if not desc_col:
                for col in fieldnames:
                     if 'description' in col.lower():
                         desc_col = col
                         break
        
        if not code_col or not desc_col:
            print(f"Could not identify columns. Fieldnames: {fieldnames}")
            # Fallback hardcoded
            if 'ICD-9-CM' in fieldnames: code_col = 'ICD-9-CM'
            if 'Procedure Code Description' in fieldnames: desc_col = 'Procedure Code Description'
            
        print(f"Using Code Col: {code_col}, Desc Col: {desc_col}")
            
        for row in csv_reader:
            if not code_col or not desc_col: break
            
            raw_code = row[code_col]
            desc = row[desc_col]
            
            # Clean Code: remove '.' and pad
            clean_code = raw_code.replace('.', '').strip()
            
            if len(clean_code) < 3 and clean_code.isdigit():
                 clean_code = clean_code.zfill(3)
            
            descriptions[clean_code] = desc
            
    except Exception as e:
        print(f"Error fetching descriptions: {e}")
        import traceback
        traceback.print_exc()
        
    return descriptions

def main():
    input_csv = 'icd9_procedure_hierarchy.csv'
    output_csv = 'icd9_procedure_hierarchy_complete.csv'
    
    # Check Label File Existence
    import os
    if os.path.exists('CCS_Services_Procedures_Labels.txt'):
        print("Found CCS_Services_Procedures_Labels.txt")
    else:
        print("CCS_Services_Procedures_Labels.txt NOT FOUND in current directory.")
        # List dir to prove
        print(f"CWD: {os.getcwd()}")
        print(f"Dir listing: {os.listdir('.')}")
    
    # 1. Load current data
    rows = []
    with open(input_csv, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            rows.append(row)
            
    print(f"Loaded {len(rows)} rows from {input_csv}")
    
    # 2. Update L3 Labels
    l3_labels = load_l3_labels('CCS_Services_Procedures_Labels.txt')
    if l3_labels:
        print(f"Loaded {len(l3_labels)} L3 labels.")
        # Debug first label
        k = list(l3_labels.keys())[0]
        print(f"Sample Label: {k} -> {l3_labels[k]}")
        
        updated_l3 = 0
        for row in rows:
            ccs_code = row['L3_Code']
            # strip to be safe
            if ccs_code and ccs_code.strip() in l3_labels:
                row['L3_Label'] = l3_labels[ccs_code.strip()]
                updated_l3 += 1
        print(f"Updated {updated_l3} L3 labels.")
    else:
        print("No L3 labels loaded.")
    
    # 3. Fetch and Update Descriptions
    url = "https://raw.githubusercontent.com/CMSgov/bluebutton-data-server/master/bluebutton-server-app/src/main/resources/samhsa-related-codes/codes-icd-9-procedure.csv"
    descriptions = fetch_descriptions(url)
    
    with open('debug.log', 'w') as log:
        if descriptions:
            print(f"Fetched {len(descriptions)} descriptions.")
            log.write(f"Fetched {len(descriptions)} descriptions.\n")
            
            # Debug keys
            debug_keys = list(descriptions.keys())[:5]
            log.write(f"Sample Desc Keys: {debug_keys}\n")
            log.write(f"Sample Desc Values: {[descriptions[k] for k in debug_keys]}\n")
            
            # Check matching against rows
            row_codes = [r['Procedure_Code'] for r in rows[:5]]
            log.write(f"Sample Row Codes: {row_codes}\n")
            
            updated_desc = 0
            for row in rows:
                proc_code = row['Procedure_Code']
                # Try exact match first
                if proc_code in descriptions:
                    row['Procedure_Description'] = descriptions[proc_code]
                    updated_desc += 1
                else:
                    # Debug one failure
                    if updated_desc == 0 and len(rows) > 0:
                         # log.write(f"Failed match: Row '{proc_code}' not in descriptions.\n")
                         pass
            print(f"Updated {updated_desc} procedure descriptions.")
            log.write(f"Updated {updated_desc} procedure descriptions.\n")
        else:
            print("No descriptions updated due to failure.")
            log.write("No descriptions updated due to failure.\n")

    # 4. Save
    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved complete file to {output_csv}")
    
    # 5. Verification
    print("\nVerification - Random Sample:")
    import random
    sample_rows = random.sample(rows, min(3, len(rows)))
    for r in sample_rows:
        print(f"Code: {r['Procedure_Code']}, Desc: {r['Procedure_Description']}, L3 Label: {r['L3_Label']}")

if __name__ == "__main__":
    main()
