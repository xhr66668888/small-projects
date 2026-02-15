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

def parse_icd9_mapping(file_path):
    """Parse ICD-9 mapping file"""
    mappings = {}
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip() and not line.startswith('#') and not line.startswith('Appendix'):
                # Look for lines with procedure codes (numbers)
                parts = line.strip().split()
                if len(parts) >= 2:
                    # Check if first part looks like a CCS category number
                    if re.match(r'^\d+', parts[0]):
                        # The rest are procedure codes
                        ccs_code = parts[0]
                        for part in parts[1:]:
                            if re.match(r'^\d', part):  # Starts with digit
                                # Handle codes with and without decimal points
                                code = part.rstrip('.')
                                mappings[code] = ccs_code
    print(f"Parsed {len(mappings)} ICD-9 to CCS mappings")
    return mappings

def parse_ccs_hierarchy(file_path):
    """Parse CCS hierarchy tree file"""
    hierarchy = {}
    current_l1_code = None
    current_l1_label = None
    current_l2_code = None
    current_l2_label = None
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip()
            if not line.strip() or line.startswith('#') or line.startswith('Appendix') or 'CCS Code' in line:
                continue
                
            # Count leading spaces to determine level
            stripped_line = line.lstrip()
            indent_level = len(line) - len(stripped_line)
            
            # Parse based on indentation level
            if indent_level <= 1:  # L1 level
                # Pattern: number followed by text
                match = re.match(r'^(\d+)\s+(.+?)\s+\d+', stripped_line)
                if match:
                    current_l1_code = match.group(1)
                    current_l1_label = match.group(2).strip()
            elif indent_level in [2, 3, 4]:  # L2 level
                # Pattern: number.number followed by text and bracketed CCS code
                match = re.match(r'^(\d+\.\d+)\s+(.+?)\s*\[(\d+)\.\]', stripped_line)
                if match:
                    current_l2_code = match.group(1)
                    current_l2_label = match.group(2).strip()
                    ccs_code = match.group(3)
                    hierarchy[ccs_code] = {
                        'L3_Code': ccs_code,
                        'L3_Label': current_l2_label,  # Using L2 label as L3 label since there's no separate L3 in this file
                        'L2_Code': current_l2_code,
                        'L2_Label': current_l2_label,
                        'L1_Code': current_l1_code,
                        'L1_Label': current_l1_label
                    }
            # Note: This file format doesn't seem to have explicit L3 level entries
    
    print(f"Parsed {len(hierarchy)} CCS hierarchy entries")
    return hierarchy

def process_icd9_data(cms_dict):
    """Process ICD-9 data to create standard and 5-level versions"""
    # Parse files
    icd9_mappings = parse_icd9_mapping("data/icd9_ccs_single_map.txt")
    ccs_hierarchy = parse_ccs_hierarchy("data/ccs_multi_hierarchy_tree.txt")
    
    # Match ICD-9 codes to hierarchy
    matched_data = []
    for code, ccs_code in icd9_mappings.items():
        if ccs_code in ccs_hierarchy:
            record = ccs_hierarchy[ccs_code].copy()
            record['Procedure_Code'] = code
            record['Procedure_Description'] = cms_dict.get(code, "")
            
            # Check for orphan records (missing L1 or L2)
            if record['L1_Code'] and record['L2_Code']:
                matched_data.append(record)
    
    print(f"Matched {len(matched_data)} ICD-9 records with complete hierarchy")
    
    # Standard output (without L4)
    standard_fields = ['Procedure_Code', 'Procedure_Description', 
                      'L3_Code', 'L3_Label', 
                      'L2_Code', 'L2_Label', 
                      'L1_Code', 'L1_Label']
    
    with open("output/icd9_procedure_hierarchy_standard.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=standard_fields)
        writer.writeheader()
        writer.writerows(matched_data)
    
    # 5-Level output (with L4)
    l4_fields = ['Procedure_Code', 'Procedure_Description',
                 'L4_Code', 'L4_Label'] + standard_fields[2:]
    
    with open("output/icd9_procedure_hierarchy_5level.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=l4_fields)
        writer.writeheader()
        
        for record in matched_data:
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