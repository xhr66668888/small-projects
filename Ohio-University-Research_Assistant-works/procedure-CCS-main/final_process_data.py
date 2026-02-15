import csv
import os
import re

def load_cms_dictionary():
    """Load CMS dictionary to map ICD-9 codes to descriptions"""
    try:
        cms_dict = {}
        with open("data/cms_icd9_desc_dictionary.txt", 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split(' ', 1)
                if len(parts) >= 2:
                    code, description = parts[0], parts[1]
                    cms_dict[code] = description
                
        print(f"Loaded {len(cms_dict)} entries from CMS dictionary")
        return cms_dict
    except Exception as e:
        print(f"Error loading CMS dictionary: {e}")
        return {}

def parse_icd9_data():
    """
    Parse ICD-9 data from both files:
    1. icd9_ccs_single_map.txt - maps procedure codes to CCS categories
    2. ccs_multi_hierarchy_tree.txt - provides full hierarchy information
    """
    # First, parse the single map file to get procedure code to CCS mappings
    proc_to_ccs = {}  # Maps procedure codes to CCS categories
    
    with open("data/icd9_ccs_single_map.txt", 'r', encoding='utf-8') as f:
        current_ccs = None
        for line in f:
            line = line.rstrip()
            if not line.strip() or line.startswith('#') or line.startswith('Appendix'):
                continue
                
            # Check if this is a CCS category definition line
            category_match = re.match(r'^(\d+)\s+(.+)$', line.strip())
            if category_match:
                current_ccs = category_match.group(1)
                continue
            
            # If we have a current CCS category, this line contains procedure codes
            if current_ccs:
                # Extract all procedure codes from the line
                codes = re.findall(r'\b\d+\.\d+|\b\d+[a-zA-Z]*', line)
                for code in codes:
                    clean_code = code.rstrip('.')  # Remove trailing periods
                    proc_to_ccs[clean_code] = current_ccs
    
    print(f"Parsed {len(proc_to_ccs)} ICD-9 procedure to CCS mappings")
    
    # Now parse the hierarchy tree to get full hierarchical information
    hierarchy = {}  # Maps CCS codes to full hierarchy
    
    current_l1_code = None
    current_l1_label = None
    current_l2_code = None
    current_l2_label = None
    
    with open("data/ccs_multi_hierarchy_tree.txt", 'r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip()
            if not line.strip() or line.startswith('#') or line.startswith('Appendix') or 'CCS Code' in line:
                continue
                
            # Count leading spaces to determine level
            stripped_line = line.lstrip()
            indent_level = len(line) - len(stripped_line)
            
            # Parse based on indentation level
            if indent_level <= 1 and re.match(r'^\d+\s+', stripped_line):  # L1 level
                # Pattern: number followed by text and CCS codes
                match = re.match(r'^(\d+)\s+(.+?)\s+(\d+(?:\s+\d+)*)$', stripped_line)
                if match:
                    current_l1_code = match.group(1)
                    current_l1_label = match.group(2).strip()
            elif indent_level in [2, 3, 4] and re.match(r'^\d+\.\d+', stripped_line):  # L2 level
                # Pattern: number.number followed by text and bracketed CCS code
                match = re.match(r'^(\d+\.\d+)\s+(.+?)\s*\[(\d+)\.?]', stripped_line)
                if match:
                    current_l2_code = match.group(1)
                    current_l2_label = match.group(2).strip()
                    ccs_code = match.group(3)
                    # Store hierarchy info
                    hierarchy[ccs_code] = {
                        'L3_Code': ccs_code,
                        'L3_Label': current_l2_label,
                        'L2_Code': current_l2_code,
                        'L2_Label': current_l2_label,
                        'L1_Code': current_l1_code,
                        'L1_Label': current_l1_label
                    }
    
    print(f"Parsed hierarchy for {len(hierarchy)} CCS categories")
    
    # Combine the mappings with hierarchy
    complete_data = []
    for proc_code, ccs_code in proc_to_ccs.items():
        if ccs_code in hierarchy:
            record = hierarchy[ccs_code].copy()
            record['Procedure_Code'] = proc_code
            complete_data.append(record)
    
    print(f"Combined into {len(complete_data)} complete ICD-9 records")
    return complete_data

def process_icd9_data(cms_dict):
    """Process ICD-9 data to create standard and 5-level versions"""
    # Parse ICD-9 data
    icd9_data = parse_icd9_data()
    
    # Add descriptions from CMS dictionary
    for record in icd9_data:
        record['Procedure_Description'] = cms_dict.get(record['Procedure_Code'], "")
    
    # Filter out incomplete records (ones missing hierarchy levels)
    complete_data = [record for record in icd9_data 
                    if record['L1_Code'] and record['L2_Code']]
    
    print(f"Filtered to {len(complete_data)} ICD-9 records with complete hierarchy")
    
    # Standard output (without L4)
    standard_fields = ['Procedure_Code', 'Procedure_Description', 
                      'L3_Code', 'L3_Label', 
                      'L2_Code', 'L2_Label', 
                      'L1_Code', 'L1_Label']
    
    with open("output/icd9_procedure_hierarchy_standard.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=standard_fields)
        writer.writeheader()
        writer.writerows(complete_data)
    
    # 5-Level output (with L4)
    l4_fields = ['Procedure_Code', 'Procedure_Description',
                 'L4_Code', 'L4_Label'] + standard_fields[2:]
    
    with open("output/icd9_procedure_hierarchy_5level.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=l4_fields)
        writer.writeheader()
        
        for record in complete_data:
            # Add L4 information
            l4_code = record['Procedure_Code'][:3] if len(record['Procedure_Code']) >= 3 else record['Procedure_Code']
            l4_label = cms_dict.get(l4_code, f"Category {l4_code}")
            
            l4_record = record.copy()
            l4_record['L4_Code'] = l4_code
            l4_record['L4_Label'] = l4_label
            
            writer.writerow(l4_record)
    
    print("ICD-9 processing complete")

def process_icd10_data():
    """Process ICD-10 data to create standard and 5-level versions"""
    # Read and clean ICD-10 data
    cleaned_data = []
    with open("data/icd10_ccs_combined_source.csv", 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Clean quotes from all fields
            cleaned_row = {}
            for key, value in row.items():
                cleaned_row[key.strip()] = value.strip().strip("'\"")
            
            # Rename columns to match expected structure
            record = {
                'Procedure_Code': cleaned_row.get('ICD-10-PCS CODE', ''),
                'Procedure_Description': cleaned_row.get('ICD-10-PCS CODE DESCRIPTION', ''),
                'L3_Code': cleaned_row.get('CCS CATEGORY', ''),
                'L3_Label': cleaned_row.get('CCS CATEGORY DESCRIPTION', ''),
                'L2_Code': cleaned_row.get('MULTI CCS LVL 2', ''),
                'L2_Label': cleaned_row.get('MULTI CCS LVL 2 LABEL', ''),
                'L1_Code': cleaned_row.get('MULTI CCS LVL 1', ''),
                'L1_Label': cleaned_row.get('MULTI CCS LVL 1 LABEL', '')
            }
            
            # Check for orphan records (missing L1 or L2)
            if record['L1_Code'] and record['L2_Code'] and record['Procedure_Code']:
                cleaned_data.append(record)
    
    print(f"Processed {len(cleaned_data)} ICD-10 records with complete hierarchy")
    
    # Standard output (without L4)
    standard_fields = ['Procedure_Code', 'Procedure_Description', 
                      'L3_Code', 'L3_Label', 
                      'L2_Code', 'L2_Label', 
                      'L1_Code', 'L1_Label']
    
    with open("output/icd10_procedure_hierarchy_standard.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=standard_fields)
        writer.writeheader()
        writer.writerows(cleaned_data)
    
    # 5-Level output (with L4)
    l4_fields = ['Procedure_Code', 'Procedure_Description',
                 'L4_Code', 'L4_Label'] + standard_fields[2:]
    
    with open("output/icd10_procedure_hierarchy_5level.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=l4_fields)
        writer.writeheader()
        
        for record in cleaned_data:
            # Add L4 information
            l4_code = record['Procedure_Code'][:3] if len(record['Procedure_Code']) >= 3 else record['Procedure_Code']
            l4_label = f"ICD-10 Root Operation {l4_code}"
            
            l4_record = record.copy()
            l4_record['L4_Code'] = l4_code
            l4_record['L4_Label'] = l4_label
            
            writer.writerow(l4_record)
    
    print("ICD-10 processing complete")

def main():
    """Main function to process both ICD-9 and ICD-10 data"""
    # Create output directory if it doesn't exist
    if not os.path.exists("output"):
        os.makedirs("output")
        print("Created output directory")
    
    print("Loading CMS dictionary...")
    cms_dict = load_cms_dictionary()
    
    print("\nProcessing ICD-9 data...")
    process_icd9_data(cms_dict)
    
    print("\nProcessing ICD-10 data...")
    process_icd10_data()
    
    print("\nAll processing complete!")
    print("Output files generated in /output directory:")
    print("- icd9_procedure_hierarchy_standard.csv")
    print("- icd9_procedure_hierarchy_5level.csv")
    print("- icd10_procedure_hierarchy_standard.csv")
    print("- icd10_procedure_hierarchy_5level.csv")

if __name__ == "__main__":
    main()