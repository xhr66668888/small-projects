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

def parse_icd9_mapping_and_hierarchy():
    """Parse ICD-9 mapping file and build hierarchy"""
    mappings = {}  # Maps procedure code to CCS category
    hierarchy = {}  # Maps CCS category to hierarchy info
    
    current_ccs_category = None
    current_ccs_description = None
    
    with open("data/icd9_ccs_single_map.txt", 'r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip()
            if not line.strip() or line.startswith('#') or line.startswith('Appendix'):
                continue
            
            # Check if this is a CCS category line (starts with number followed by description)
            category_match = re.match(r'^(\d+)\s+(.+)$', line.strip())
            if category_match:
                current_ccs_category = category_match.group(1)
                current_ccs_description = category_match.group(2).strip()
                # Store hierarchy info
                hierarchy[current_ccs_category] = {
                    'L3_Code': current_ccs_category,
                    'L3_Label': current_ccs_description,
                    'L2_Code': '',  # We'll populate these from the hierarchy file
                    'L2_Label': '',
                    'L1_Code': '',
                    'L1_Label': ''
                }
                continue
            
            # If we have a current category, this line contains procedure codes
            if current_ccs_category:
                # Split line into codes
                codes = line.strip().split()
                for code in codes:
                    if re.match(r'^\d', code):  # Starts with digit
                        # Clean code (remove trailing periods)
                        clean_code = code.rstrip('.')
                        mappings[clean_code] = current_ccs_category
                        
    print(f"Parsed {len(mappings)} ICD-9 to CCS mappings")
    print(f"Parsed {len(hierarchy)} CCS hierarchy entries")
    return mappings, hierarchy

def enrich_icd9_hierarchy(hierarchy):
    """Add L1/L2 information from the hierarchy tree file"""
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
                # Pattern: number followed by text
                match = re.match(r'^(\d+)\s+(.+?)\s+\d+', stripped_line)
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
                    # Update hierarchy with L1/L2 info
                    if ccs_code in hierarchy:
                        hierarchy[ccs_code]['L2_Code'] = current_l2_code
                        hierarchy[ccs_code]['L2_Label'] = current_l2_label
                        hierarchy[ccs_code]['L1_Code'] = current_l1_code
                        hierarchy[ccs_code]['L1_Label'] = current_l1_label
    
    # Filter out entries without complete hierarchy
    complete_hierarchy = {k: v for k, v in hierarchy.items() 
                         if v['L1_Code'] and v['L2_Code']}
    
    print(f"Enriched hierarchy with L1/L2 info, {len(complete_hierarchy)} complete entries")
    return complete_hierarchy

def process_icd9_data(cms_dict):
    """Process ICD-9 data to create standard and 5-level versions"""
    # Parse files
    icd9_mappings, hierarchy = parse_icd9_mapping_and_hierarchy()
    enriched_hierarchy = enrich_icd9_hierarchy(hierarchy)
    
    # Match ICD-9 codes to hierarchy
    matched_data = []
    for code, ccs_code in icd9_mappings.items():
        if ccs_code in enriched_hierarchy:
            record = enriched_hierarchy[ccs_code].copy()
            record['Procedure_Code'] = code
            record['Procedure_Description'] = cms_dict.get(code, "")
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